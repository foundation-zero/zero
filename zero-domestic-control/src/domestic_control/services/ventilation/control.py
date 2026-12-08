import asyncio
import logging
from asyncio import TaskGroup, sleep
from collections.abc import Callable, Coroutine, Generator
from functools import partial
from typing import assert_never

from domestic_control.messages import (
    RoomCo2Setpoint,
    Ventilation,
)
from domestic_control.mqtt import (
    ControlReceive,
)
from domestic_control.sink import Sink

from .constants import ROOM_INDICES
from .interface import VentilationInterface
from .properties import (
    ActualCo2,
    Co2Setpoint,
    VentilationProperty,
    VentilationUpdate,
)

VENTILATION_CONTROL_BUS_INTERVAL_SEC = 0.1  # 100 ms

type CommOp = Callable[[], None]

logger = logging.getLogger(__name__)


class VentilationControl:
    """This class is responsible for balancing the control messages between the control system and the ventilation system.

    Managing ventilation comms means looping through the rooms and their properties and checking if the values have changed.
    This is done in a single process to prevent overloading the system with too many requests.
    Queues are used to communicate between the different parts of the system.
    _write_ops contains the write requests to the ventilation bus
    _control_messages is used to signal a change to the control process
    """

    def __init__(
        self,
        receiver: ControlReceive,
        ventilation: VentilationInterface,
        data_collection: Sink,
    ) -> None:
        self._receiver = receiver
        self._control_messages: asyncio.Queue[RoomCo2Setpoint | VentilationUpdate] = (
            asyncio.Queue()
        )
        self._rooms = {
            room_id: Ventilation(
                id=room_id,
                actual_co2=None,
                co2_setpoint=None,
            )
            for room_id in ROOM_INDICES
        }
        self._data_collection = data_collection
        self._ventilation = ventilation
        self._write_ops: asyncio.Queue[CommOp] = asyncio.Queue()

    def read_ops(self) -> Generator[Callable[[], tuple[str, VentilationProperty]]]:
        def _read_data(
            op: Callable[[str], float],
            room_id: str,
            prop: Callable[[float], VentilationProperty],
        ) -> tuple[str, VentilationProperty]:
            result = op(room_id)
            return room_id, prop(result)

        while True:
            for op, prop in [
                (
                    self._ventilation.read_room_co2_setpoint,
                    Co2Setpoint,
                ),
                (self._ventilation.read_room_co2, ActualCo2),
            ]:
                for room_id in ROOM_INDICES:
                    yield partial(_read_data, op, room_id, prop)

    async def _receive_control_messages(self) -> None:
        async for message in self._receiver.messages:
            if isinstance(message, RoomCo2Setpoint):
                await self._control_messages.put(message)

    async def _ventilation_comms(self) -> None:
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
                    logger.debug(f"Update for {room_id} {prop}. Old value: {old_value}")
                    await self._control_messages.put(
                        VentilationUpdate(room=room_id, value=prop)
                    )
                    prop.set(self._rooms[room_id])

        while True:
            async with TaskGroup() as tg:
                tg.create_task(_step())
                tg.create_task(sleep(VENTILATION_CONTROL_BUS_INTERVAL_SEC))

    async def _control_systems(self) -> None:
        while True:
            message = await self._control_messages.get()
            if isinstance(message, RoomCo2Setpoint):
                self._rooms[message.id].co2_setpoint = message.co2
                msg_co2: RoomCo2Setpoint = message
                logger.info(f"CO2 setpoint changed: {message.id}: {message.co2}")
                await self._write_ops.put(
                    partial(
                        self._ventilation.write_room_co2_setpoint,
                        msg_co2.id,
                        msg_co2.co2,
                    )
                )
                await self._data_collection.send(self._rooms[message.id])
            elif isinstance(message, VentilationUpdate):
                logger.info(
                    f"Ventilation update received: {message.room}: {message.value}"
                )
                await self._data_collection.send(self._rooms[message.room])
            else:
                assert_never(message)

    def _write_pending(self) -> None:
        while not self._write_ops.empty():
            self._write_ops.get_nowait()()

    async def run(self) -> Coroutine[None, None, None]:
        """Run the VentilationControl service.

        The returned awaitable finishes when the control is actually running.
        Then the coroutine contained within can be run in an event loop.
        """
        await self._receiver.listen()

        async def _run() -> None:
            try:
                async with TaskGroup() as tg:
                    tg.create_task(self._receive_control_messages())
                    tg.create_task(self._ventilation_comms())
                    tg.create_task(self._control_systems())
            finally:
                # The setpoints may already be published, and the bus is not
                # MQTT, so they are written even though the MQTT session ended.
                self._write_pending()

        return _run()
