import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from aiomqtt import Client
from aiomqtt import Client as MqttClient

from loads.config import Settings

logger = structlog.stdlib.get_logger("sensor_stub")


INTERVAL = 5


class ConditionsStub:
    def __init__(
        self,
        mqtt_client: Client,
        topic: str = "loads/sensor_input",
        interval: int = INTERVAL,
    ) -> None:
        self._mqtt_client = mqtt_client
        self._topic = topic
        self._interval = interval

    @asynccontextmanager
    @staticmethod
    async def init_from_settings(settings: Settings) -> AsyncGenerator[ConditionsStub]:
        async with MqttClient(
            settings.mqtt_host,
            settings.mqtt_port,
            identifier=settings.mqtt_stub_client_id,
            username=settings.mqtt_username,
            password=settings.mqtt_password,
        ) as mqtt_client:
            yield ConditionsStub(mqtt_client=mqtt_client)

    async def run(self) -> None:
        """Stub to publish conditions to MQTT for development purposes."""
        logger.info("Starting stub to publish conditions")
        while True:
            await self._mqtt_client.publish(
                self._topic,
                '{"awa": 45.0, "aws": 12.0, "pcs_mode": {"fwd": "propulsion", "aft": "idle"}, "sails": ["full-main-sail", "main-blade", "full-mizzen-sail"]}',
            )
            await asyncio.sleep(self._interval)
