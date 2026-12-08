import logging
from collections.abc import AsyncIterable, Awaitable

import aiomqtt
import zero_aiomqtt
from aiomqtt import Message as MqttMessage
from aiomqtt import MqttError

from domestic_control.messages import (
    Amplifier,
    Blind,
    LightingGroup,
    Message,
    Model,
    RoomCo2Setpoint,
    RoomHumiditySetpoint,
    RoomTemperatureSetpoint,
)

logger = logging.getLogger(__name__)

# Seconds a publish waits for the broker's ack: a half-open broker would
# otherwise hold each publish for aiomqtt's 10 s default.
PUBLISH_TIMEOUT = 5

type OutgoingMessage = Message | Model
# The control pod keeps reconnecting clients; the API opens one per request.
type Client = zero_aiomqtt.Client | aiomqtt.Client


class DropWhileDown:
    """Drops publishes that fail with an ``MqttError``; none is sent later.

    Warns once per outage per sender: a publish that succeeds ends the outage.
    """

    def __init__(self) -> None:
        self._dropping = False

    async def publish(self, publish: Awaitable[None], what: str) -> None:
        try:
            await publish
        except MqttError as error:
            log = logger.debug if self._dropping else logger.warning
            log(f"MQTT is down, dropping {what}: {error}")
            self._dropping = True
        else:
            self._dropping = False


async def send_message(mqtt: Client, message: OutgoingMessage) -> None:
    exclude = {"id"} if ":id" in message.TOPIC else set()
    payload = message.model_dump_json(exclude_none=True, exclude=exclude)
    topic = message.TOPIC.replace(":id", message.id)
    await mqtt.publish(topic, payload, qos=1, timeout=PUBLISH_TIMEOUT)


class DataCollection:
    """MQTT interface for data collection."""

    def __init__(self, mqtt: Client) -> None:
        self._mqtt = mqtt
        self._drop = DropWhileDown()

    async def send(self, message: OutgoingMessage) -> None:
        await self._drop.publish(
            send_message(self._mqtt, message), type(message).__name__
        )

    async def send_amplifier(self, amplifier: Amplifier) -> None:
        await self.send(amplifier)

    async def send_blind(self, blind: Blind) -> None:
        await self.send(blind)

    async def send_lighting_group(self, lighting_group: LightingGroup) -> None:
        await self.send(lighting_group)


class ControlSend:
    """The sender of commands to the control system."""

    def __init__(self, mqtt: Client) -> None:
        self._mqtt = mqtt

    async def send_room_temperature_setpoint(
        self, room: str, temperature: float
    ) -> None:
        await send_message(
            self._mqtt, RoomTemperatureSetpoint(id=room, temperature=temperature)
        )

    async def send_room_humidity_setpoint(self, room: str, humidity: float) -> None:
        await send_message(self._mqtt, RoomHumiditySetpoint(id=room, humidity=humidity))

    async def send_room_co2_setpoint(self, room: str, co2: float) -> None:
        await send_message(self._mqtt, RoomCo2Setpoint(id=room, co2=co2))


type ControlMessages = RoomTemperatureSetpoint | RoomHumiditySetpoint | RoomCo2Setpoint
_CONTROL_LISTEN_MESSAGE: list[type[ControlMessages]] = [
    RoomTemperatureSetpoint,
    RoomHumiditySetpoint,
    RoomCo2Setpoint,
]


class ControlReceive:
    """The receiver of commands sent to the control system."""

    def __init__(self, mqtt: Client) -> None:
        self._mqtt = mqtt

    async def listen(self) -> None:
        for topic in _CONTROL_LISTEN_MESSAGE:
            logger.debug(f"listening to {topic.wildcard().value}")
            await self._mqtt.subscribe(topic.wildcard().value, qos=1)

    def _parse_message(self, message: MqttMessage) -> ControlMessages | None:
        for cls in _CONTROL_LISTEN_MESSAGE:
            if message.topic.matches(cls.wildcard()):
                if not isinstance(message.payload, str | bytes):
                    raise ValueError(f"invalid message {message.topic.value}")
                context = (
                    {"id": topic_id}
                    if (topic_id := cls.extract_id(message.topic))
                    else {}
                )
                return cls.model_validate_json(message.payload, context=context)
        return None

    @property
    async def messages(self) -> AsyncIterable[ControlMessages]:
        async for message in self._mqtt.messages:
            if control_msg := self._parse_message(message):
                yield control_msg
