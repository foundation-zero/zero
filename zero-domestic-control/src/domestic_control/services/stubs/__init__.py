from asyncio import TaskGroup
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import NamedTuple

from zero_aiomqtt import Reconnector, new_client

from domestic_control.config import Settings
from domestic_control.mqtt import unwrap_mqtt_errors
from domestic_control.services.stubs.ac import AcStub
from domestic_control.services.stubs.av import AvStub
from domestic_control.services.stubs.ventilation import VentilationStub


class ServiceSettings(NamedTuple):
    host: str
    port: int


class Stub:
    """Main stub class for the domestic control system delegating to various substubs."""

    def __init__(
        self,
        mqtt_settings: ServiceSettings,
        air_conditioning_settings: ServiceSettings,
        ventilation_settings: ServiceSettings,
    ) -> None:
        self._mqtt_settings = mqtt_settings
        self._ac_stub = AcStub(
            host=air_conditioning_settings.host, port=air_conditioning_settings.port
        )
        self._ventilation_stub = VentilationStub(
            host=ventilation_settings.host, port=ventilation_settings.port
        )
        self._reconnector = Reconnector()

    async def run(self) -> None:
        async with TaskGroup() as tg:
            tg.create_task(self._reconnector.run(self._av_session))
            tg.create_task(self._ac_stub.run())
            tg.create_task(self._ventilation_stub.run())

    async def _av_session(self) -> None:
        """Run the AV stub, whose PDU ports start off again, on a new MQTT client."""
        async with new_client(
            self._mqtt_settings.host, port=self._mqtt_settings.port
        ) as mqtt_client:
            av_run = await AvStub(mqtt_client).run()
            self._reconnector.mark_connected()
            async with unwrap_mqtt_errors():
                await av_run

    @staticmethod
    @asynccontextmanager
    async def from_settings(settings: Settings) -> AsyncGenerator[Stub]:
        yield Stub(
            ServiceSettings(settings.mqtt_host, settings.mqtt_port),
            ServiceSettings(
                settings.air_conditioning_host, settings.air_conditioning_port
            ),
            ServiceSettings(settings.ventilation_host, settings.ventilation_port),
        )
