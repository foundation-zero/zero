# Adapted from THRS messaging (zero-thrs-control/src/thrs/graphql/messaging.py)

import logging
import time
from collections.abc import Callable, Coroutine
from datetime import timedelta
from typing import Any

from aiomqtt import Client as MqttClient
from aiomqtt import Message
from pydantic import ValidationError

from loads.registry import AlarmDefinition, MessagingModule, VariableDefinition
from loads.sensors import LoadsModel

logger = logging.getLogger(__name__)


class MessageReceiver[T: LoadsModel]:
    """Receiver for MQTT messages of a specific type and topic."""

    def __init__(
        self,
        cls: type[T],
        topic: str,
        max_age: timedelta,
        clock: Callable[[], float],
    ) -> None:
        self._cls = cls
        self._last: T | None = None
        self._received_at: float | None = None
        self._max_age_s = max_age.total_seconds()
        self._clock = clock
        self._topic = topic

    @property
    def last(self) -> T | None:
        """The last message, or None when none arrived within the max age."""
        if self._received_at is None:
            return None
        if self._clock() - self._received_at > self._max_age_s:
            return None
        return self._last

    async def handle(self, msg: T) -> None:
        self._last = msg
        self._received_at = self._clock()

    @property
    def cls(self) -> type[T]:
        return self._cls

    @property
    def topic(self) -> str:
        return self._topic


class Messaging:
    """Messaging system handling MQTT messages and dispatching them to appropriate receivers."""

    def __init__(
        self,
        mqtt_client: MqttClient,
        modules: list[MessagingModule],
        variable_definitions: dict[str, VariableDefinition],
        alarm_definitions: dict[str, AlarmDefinition],
        max_message_age: timedelta,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._mqtt_client = mqtt_client
        self._modules = modules
        self._variable_definitions = variable_definitions
        self._alarm_definitions = alarm_definitions
        self._receivers: dict[str, MessageReceiver[LoadsModel]] = {
            topic: MessageReceiver(
                cls=model, topic=topic, max_age=max_message_age, clock=clock
            )
            for module in self._modules
            for topic, model in module.models_by_topic.items()
        }

    async def run(self) -> Coroutine[Any, Any, None]:
        for module in self._modules:
            topics = set(module.topics)
            for topic in topics:
                await self._mqtt_client.subscribe(topic, qos=1)

        async def _run(self: Messaging) -> None:
            async for message in self._mqtt_client.messages:
                if message.payload == b"":
                    continue

                if (receiver := self._match_receiver(message)) and (
                    parsed := self._parse_message(message, receiver.cls)
                ):
                    await receiver.handle(parsed)

        return _run(self)

    def _match_receiver(self, message: Message) -> MessageReceiver[LoadsModel] | None:
        return self._receivers.get(message.topic.value, None)

    def _parse_message[T: LoadsModel](
        self, message: Message, model: type[T]
    ) -> T | None:
        if not isinstance(message.payload, str | bytes):
            raise TypeError(f"Expected string or bytes, got {type(message.payload)}")
        try:
            return model.parse_message_payload(message.payload)
        except (ValidationError, ValueError, TypeError) as e:
            logger.error(
                f"Failed to parse message payload for topic {message.topic.value}: {e}"
            )
            return None

    def get_variable_value(self, variable_id: str) -> float | None:
        if variable := self._variable_definitions.get(variable_id):
            receiver = self._receivers[variable.topic]

            if (last := receiver.last) is None:
                return None

            return variable.get_actual(last)
        raise ValueError(f"Variable {variable_id} is not defined.")

    def _get_alarm_value[T](
        self,
        alarm_id: str,
        value: Callable[[AlarmDefinition], Callable[[LoadsModel], T]],
    ) -> T | None:
        if alarm := self._alarm_definitions.get(alarm_id):
            receiver = self._receivers[alarm.topic]

            if (last := receiver.last) is None:
                return None

            return value(alarm)(last)
        raise ValueError(f"Alarm {alarm_id} is not defined.")

    def get_alarm_active_for(self, alarm_id: str) -> bool | None:
        return self._get_alarm_value(alarm_id, lambda alarm: alarm.get_active)

    def get_alarm_actual_for(self, alarm_id: str) -> float | None:
        return self._get_alarm_value(alarm_id, lambda alarm: alarm.get_actual)

    def get_alarm_threshold_for(self, alarm_id: str) -> float | None:
        return self._get_alarm_value(alarm_id, lambda alarm: alarm.get_threshold)

    def get_variable_definition(self, variable: str) -> VariableDefinition | None:
        return self._variable_definitions.get(variable)
