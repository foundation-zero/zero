import asyncio
from collections.abc import AsyncIterator
from unittest.mock import AsyncMock, MagicMock

import pytest
from aiomqtt import MqttError

from domestic_control.messages import (
    RoomCo2Setpoint,
    RoomTemperatureSetpoint,
    Ventilation,
)
from domestic_control.mqtt import ControlMessages
from domestic_control.services.ac import AcControl
from domestic_control.services.ac import control as ac_control
from domestic_control.services.ventilation import control as ventilation_control
from domestic_control.services.ventilation.control import VentilationControl


@pytest.fixture(autouse=True)
def slow_bus(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ac_control, "AC_CONTROL_BUS_INTERVAL", 60)
    monkeypatch.setattr(ventilation_control, "VENTILATION_CONTROL_BUS_INTERVAL_SEC", 60)


def _receiver(message: ControlMessages) -> MagicMock:
    async def messages() -> AsyncIterator[ControlMessages]:
        # Arrive while the bus loop sleeps, so only the session's end can write it.
        await asyncio.sleep(0.01)
        yield message
        await asyncio.Event().wait()

    receiver = MagicMock()
    receiver.listen = AsyncMock()
    receiver.messages = messages()
    return receiver


async def test_ac_writes_a_setpoint_still_queued_when_the_session_ends():
    async def set_room_temperature_setpoint(_room: str, temperature: float) -> None:
        if temperature == 21.5:
            raise MqttError("lost")

    thrs = MagicMock()
    thrs.set_room_temperature_setpoint = AsyncMock(
        side_effect=set_room_temperature_setpoint
    )
    termodinamica = MagicMock()
    control = AcControl(
        _receiver(RoomTemperatureSetpoint(id="owners-cabin", temperature=21.5)),
        termodinamica,
        thrs,
        AsyncMock(),
    )

    with pytest.raises(ExceptionGroup):
        await (await control.run())

    termodinamica.write_room_temperature_setpoint.assert_called_once_with(
        "owners-cabin", 21.5
    )


async def test_ventilation_writes_a_setpoint_still_queued_when_the_session_ends():
    async def send(message: object) -> None:
        if isinstance(message, Ventilation) and message.co2_setpoint == 800:
            raise MqttError("lost")

    ventilation = MagicMock()
    control = VentilationControl(
        _receiver(RoomCo2Setpoint(id="owners-cabin", co2=800)),
        ventilation,
        AsyncMock(send=AsyncMock(side_effect=send)),
    )

    with pytest.raises(ExceptionGroup):
        await (await control.run())

    ventilation.write_room_co2_setpoint.assert_called_once_with("owners-cabin", 800)
