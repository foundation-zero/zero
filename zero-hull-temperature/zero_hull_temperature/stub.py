import asyncio
import json
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Coroutine

from aiomqtt import Client as MqttClient
from jsonpath_ng.parser import parse
from pyModbusTCP.server import ModbusServer
from zero_modbus_bridge.settings import ModbusSettings, MqttSettings
from zero_modbus_bridge.stub import MultiUnitDataHandler

from zero_hull_temperature.addresses import HULL_TEMPERATURE_TOPIC
from zero_hull_temperature.mqtt import MqttValue

TIME_TO_WAKE = 1  # seconds to wait before enabling Modbus server
TIME_TO_SLEEP = 0


class Stub:
    def __init__(
        self,
        mqtt: MqttClient,
        modbus: ModbusServer,
        topic: str,
        json_path: str,
    ) -> None:
        self._mqtt = mqtt
        self._modbus = modbus
        self._topic = topic
        self._json_path = parse(json_path)

    @asynccontextmanager
    @staticmethod
    async def from_settings(
        modbus_settings: ModbusSettings,
        mqtt_settings: MqttSettings,
        topic: str,
        json_path: str,
        default_temperature: float,
    ) -> AsyncGenerator[Stub]:
        async with MqttClient(
            mqtt_settings.mqtt_host,
            mqtt_settings.mqtt_port,
            identifier=mqtt_settings.mqtt_client_id,
            username=mqtt_settings.mqtt_username,
            password=mqtt_settings.mqtt_password,
        ) as mqtt:
            data_handler = MultiUnitDataHandler(
                [HULL_TEMPERATURE_TOPIC], float_default=default_temperature
            )
            yield Stub(
                mqtt,
                modbus_settings.modbus_server(data_handler),
                topic,
                json_path,
            )

    async def _check_for_enable(self) -> None:
        async for message in self._mqtt.messages:
            if message.topic.matches(self._topic) and isinstance(
                message.payload, str | bytes
            ):
                payload = (
                    str(message.payload, "utf-8")
                    if isinstance(message.payload, bytes)
                    else message.payload
                )
                data = json.loads(payload)
                result = next(iter(self._json_path.find(data)), None)
                if result:
                    value = MqttValue.model_validate(result.value, by_alias=True).value
                    if value:
                        await asyncio.sleep(TIME_TO_WAKE)
                        await self.enable_modbus()
                    else:
                        await asyncio.sleep(TIME_TO_SLEEP)
                        await self.disable_modbus()

    async def enable_modbus(self) -> None:
        self._modbus.start()

    async def disable_modbus(self) -> None:
        self._modbus.stop()

    async def run(self) -> Coroutine[None, None, None]:
        await self._mqtt.subscribe(self._topic)

        return self._check_for_enable()
