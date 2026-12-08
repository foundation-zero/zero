from typing import ClassVar

from domestic_control.messages import Message
from domestic_control.mqtt import Client as MqttClient
from domestic_control.mqtt import DropWhileDown, send_message


class RoomTemperatureSetpoint(Message):
    TOPIC: ClassVar[str] = "thrs/room-temperature-setpoint/:id"

    id: str
    temperature: float


class RoomHumiditySetpoint(Message):
    TOPIC: ClassVar[str] = "thrs/room-humidity-setpoint/:id"

    id: str
    humidity: float


class RoomCo2Setpoint(Message):
    TOPIC: ClassVar[str] = "thrs/room-co2-setpoint/:id"

    id: str
    co2: float


class Thrs:
    def __init__(self, mqtt_client: MqttClient) -> None:
        self._mqtt = mqtt_client
        self._drop = DropWhileDown()

    async def _send(self, message: Message) -> None:
        await self._drop.publish(
            send_message(self._mqtt, message), type(message).__name__
        )

    async def set_room_temperature_setpoint(
        self, room: str, temperature: float
    ) -> None:
        await self._send(RoomTemperatureSetpoint(id=room, temperature=temperature))

    async def set_room_humidity_setpoint(self, room: str, humidity: float) -> None:
        await self._send(RoomHumiditySetpoint(id=room, humidity=humidity))

    async def set_room_co2_setpoint(self, room: str, co2: float) -> None:
        await self._send(RoomCo2Setpoint(id=room, co2=co2))
