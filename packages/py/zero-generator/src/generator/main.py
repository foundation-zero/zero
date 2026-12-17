"""Publishes generated values on MQTT."""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from aiomqtt import Client as MqttClient

from .base import GeneratorConfig
from .config import Settings

logger = structlog.stdlib.get_logger("generator")


class DataGenerator:
    """Publishes generated values on their topics over one MQTT connection."""

    def __init__(self, mqtt_client: MqttClient) -> None:
        self._mqtt_client: MqttClient = mqtt_client
        self.config: list[GeneratorConfig] = []

    @asynccontextmanager
    @staticmethod
    async def init_from_settings(
        settings: Settings, identifier: str = "generator"
    ) -> AsyncGenerator[DataGenerator]:
        """Connect to the broker in `settings`, and yield a generator that publishes there."""
        async with MqttClient(
            settings.mqtt_host, settings.mqtt_port, identifier=identifier
        ) as mqtt_client:
            yield DataGenerator(mqtt_client=mqtt_client)

    async def generate(self, config: list[GeneratorConfig]) -> None:
        """Publish each config's values on its topic, at its interval, until cancelled.

        Args:
            config: The topics to publish on, each with its interval and generator.

        Example:
            import generator as gen
            from generator import GeneratorConfig
            from generator.base import JSONGenerator

            config = [
                GeneratorConfig(
                    topic="topic/test",
                    interval=10,
                    generator=JSONGenerator({
                        "justanint": gen.int_(),
                        "aws": gen.float_(0, 180),
                        "pcs_mode": gen.choice(["propulsion", "idle", "regeneration"]),
                    }),
                )
            ]
        """
        logger.info("Starting data generator")
        try:
            async with asyncio.TaskGroup() as group:
                for topic_config in config:
                    logger.debug("Creating task for topic", topic=topic_config.topic)
                    group.create_task(self._generate_single_topic(topic_config))

        except Exception:
            logger.info("Data generator stopped due to an exception")
            raise

    async def _generate_single_topic(self, config: GeneratorConfig) -> None:
        while True:
            logger.info(
                "Sending message", topic=config.topic, interval_s=config.interval
            )
            send_task = self._mqtt_client.publish(config.topic, config.generator.gen())
            sleep_task = asyncio.sleep(config.interval)
            await asyncio.gather(send_task, sleep_task)
