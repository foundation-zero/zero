import asyncio
from asyncio import TaskGroup, sleep
from collections.abc import Callable, Coroutine, Generator
from functools import partial
from typing import assert_never

import structlog

from domestic_control.messages import (
    AirConditioning,
    RoomCo2Setpoint,
    RoomHumiditySetpoint,
    RoomTemperatureSetpoint,
)
from domestic_control.mqtt import (
    ControlReceive,
)
from domestic_control.services.ac.thrs import Thrs
from domestic_control.sink import Sink

from .constants import ROOM_INDICES
from .interface import AcInterface
from .properties import (
    AcProperty,
    ActualHumidity,
    ActualTemperature,
    AcUpdate,
    HumiditySetpoint,
    TemperatureSetpoint,
)

AC_CONTROL_BUS_INTERVAL = 0.1  # 100 ms

type CommOp = Callable[[], None]

logger = structlog.stdlib.get_logger(__name__)


class AcControl:
    """This class is responsible for balancing the control messages between the control system and the termodinamica system.

    Managing Termodinamica comms means looping through the rooms and their properties and checking if the values have changed.
    This is done in a single process to prevent overloading the system with too many requests.
    Queues are used to communicate between the different parts of the system.
    _write_ops contains the write requests to the Termodinamica bus
    _control_messages is used to signal a change to the control process
    """

    def __init__(
        self,
        receiver: ControlReceive,
        termodinamica: AcInterface,
        thrs: Thrs,
        data_collection: Sink,
    ) -> None:
        self._receiver = receiver
        self._control_messages: asyncio.Queue[
            RoomTemperatureSetpoint | RoomHumiditySetpoint | AcUpdate
        ] = asyncio.Queue()
        self._rooms = {
            room_id: AirConditioning(
                id=room_id,
                actual_temperature=None,
                temperature_setpoint=None,
                actual_humidity=None,
                humidity_setpoint=None,
            )
            for room_id in ROOM_INDICES
        }
        self._data_collection = data_collection
        self._termodinamica = termodinamica
        self._thrs = thrs
        self._write_ops: asyncio.Queue[CommOp] = asyncio.Queue()

    def read_ops(self) -> Generator[Callable[[], tuple[str, AcProperty]]]:
        def _read_data(
            op: Callable[[str], float],
            room_id: str,
            prop: Callable[[float], AcProperty],
        ) -> tuple[str, AcProperty]:
            result = op(room_id)
            return room_id, prop(result)

        while True:
            for op, prop in [
                (
                    self._termodinamica.read_room_temperature_setpoint,
                    TemperatureSetpoint,
                ),
                (self._termodinamica.read_room_temperature, ActualTemperature),
                (
                    self._termodinamica.read_room_humidity_setpoint,
                    HumiditySetpoint,
                ),
                (self._termodinamica.read_room_humidity, ActualHumidity),
            ]:
                for room_id in ROOM_INDICES:
                    yield partial(_read_data, op, room_id, prop)

    async def _receive_control_messages(self) -> None:
        async for message in self._receiver.messages:
            if not isinstance(message, RoomCo2Setpoint):
                await self._control_messages.put(message)

    async def _termodinamica_comms(self) -> None:
        reads = self.read_ops()

        async def _step() -> None:
            if not self._write_ops.empty():
                write = await self._write_ops.get()
                write()
            else:
                read = next(reads)
                room_id, prop = read()
                old_value = prop.get(self._rooms[room_id])
                if old_value != prop.value:
                    logger.debug(
                        "Update for room",
                        room=room_id,
                        property=type(prop).__name__,
                        value=prop.value,
                        old_value=old_value,
                    )
                    await self._control_messages.put(AcUpdate(room=room_id, value=prop))
                    prop.set(self._rooms[room_id])

        while True:
            async with TaskGroup() as tg:
                tg.create_task(_step())
                tg.create_task(sleep(AC_CONTROL_BUS_INTERVAL))

    async def _control_systems(self) -> None:
        while True:
            message = await self._control_messages.get()
            if isinstance(message, RoomTemperatureSetpoint):
                self._rooms[message.id].temperature_setpoint = message.temperature
                # storing message to ensure type in lambda
                logger.info(
                    "Temperature setpoint changed",
                    room=message.id,
                    temperature=message.temperature,
                )
                msg_temp: RoomTemperatureSetpoint = message
                await self._write_ops.put(
                    partial(
                        self._termodinamica.write_room_temperature_setpoint,
                        msg_temp.id,
                        msg_temp.temperature,
                    )
                )
                await self._thrs.set_room_temperature_setpoint(
                    msg_temp.id, msg_temp.temperature
                )
                await self._data_collection.send(self._rooms[message.id])
            elif isinstance(message, RoomHumiditySetpoint):
                self._rooms[message.id].humidity_setpoint = message.humidity
                msg_hum: RoomHumiditySetpoint = message
                logger.info(
                    "Humidity setpoint changed",
                    room=message.id,
                    humidity=message.humidity,
                )
                await self._write_ops.put(
                    partial(
                        self._termodinamica.write_room_humidity_setpoint,
                        msg_hum.id,
                        msg_hum.humidity,
                    )
                )
                await self._thrs.set_room_humidity_setpoint(
                    msg_hum.id, msg_hum.humidity
                )
                await self._data_collection.send(self._rooms[message.id])
            elif isinstance(message, AcUpdate):
                logger.info(
                    "Ac update received",
                    room=message.room,
                    property=type(message.value).__name__,
                    value=message.value.value,
                )
                if isinstance(message.value, TemperatureSetpoint):
                    await self._thrs.set_room_temperature_setpoint(
                        message.room, message.value.value
                    )
                elif isinstance(message.value, HumiditySetpoint):
                    await self._thrs.set_room_humidity_setpoint(
                        message.room, message.value.value
                    )
                await self._data_collection.send(self._rooms[message.room])
            else:
                assert_never(message)

    async def run(self) -> Coroutine[None, None, None]:
        """Run the AcControl service.

        The returned awaitable finishes when the control is actually running.
        Then the coroutine contained within can be run in an event loop.
        """
        await self._receiver.listen()

        async def _run() -> None:
            async with TaskGroup() as tg:
                tg.create_task(self._receive_control_messages())
                tg.create_task(self._termodinamica_comms())
                tg.create_task(self._control_systems())

        return _run()
