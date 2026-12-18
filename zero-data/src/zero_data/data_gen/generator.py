import asyncio
import json
from abc import ABC, abstractmethod
from typing import Any

import structlog
from aiomqtt import MqttError
from zero_aiomqtt import Client

from zero_data.config import MQTTConfig
from zero_data.io_list.types import IOTopic, IOValue

logger = structlog.stdlib.get_logger(__name__)


class BaseGenerator(ABC):
    """Connect/loop plumbing shared by every generator.

    Owns the outer interval loop and the MQTT connection; subclasses only
    implement `send_messages`. Makes no assumption about the message model,
    so it fits both the topic-based generators and the single-value-per-topic
    ATPX generator.
    """

    def __init__(self, interval: float, mqtt_config: MQTTConfig) -> None:
        self.interval: int | float = interval
        self.mqtt_config: MQTTConfig = mqtt_config
        self._broker_down = False

    async def run(self) -> None:
        """Run the generator, sending messages at regular intervals."""
        async with Client(self.mqtt_config.host, port=self.mqtt_config.port) as client:
            while True:
                sleep_task = asyncio.sleep(self.interval)
                send_task = self._send_round(client)

                await asyncio.gather(send_task, sleep_task)

    async def _send_round(self, client: Client) -> None:
        """Send one round, or skip it while the broker is down."""
        try:
            await self.send_messages(client)
        except MqttError as error:
            if not self._broker_down:
                logger.warning("Skipping rounds until MQTT is back", error=str(error))
            self._broker_down = True
        else:
            self._broker_down = False

    @abstractmethod
    async def send_messages(self, client: Client) -> None: ...


class Generator(BaseGenerator, ABC):
    def __init__(
        self,
        interval: float,
        mqtt_config: MQTTConfig,
        topics: list[IOTopic],
    ) -> None:
        super().__init__(interval, mqtt_config)
        self.topics: list[IOTopic] = topics

    def get_topic(self, topic: IOTopic) -> str:
        return topic.topic

    def serialize_message(self, message: dict[str, Any]) -> str | bytes:
        return json.dumps(message)

    async def send_messages(self, client: Client) -> None:
        """Send values to the MQTT broker at regular intervals."""
        logger.info(
            "Sending values", topic_count=len(self.topics), interval_s=self.interval
        )
        for topic in self.topics:
            next_value = self.generate_message(topic)
            payload = self.serialize_message(next_value)
            await client.publish(self.get_topic(topic), payload)

    def generate_message(self, topic: IOTopic) -> dict[str, Any]:
        """Generate the next message for a given topic."""
        return {field.name: self.generate_random_value(field) for field in topic.fields}

    @abstractmethod
    def generate_random_value(self, field: IOValue) -> Any: ...
