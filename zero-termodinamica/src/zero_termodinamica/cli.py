import contextlib
import json
import logging
from pathlib import Path
from secrets import token_hex
from typing import Annotated, Any

from faststream import FastStream
from faststream.mqtt import MQTTBroker
from faststream.specification.asyncapi import AsyncAPI
from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings,
    CliApp,
    CliPositionalArg,
    CliSubCommand,
)
from zero_modbus_bridge.bridge import ModbusBridge
from zero_modbus_bridge.commands import ModbusCommand, register_commands
from zero_modbus_bridge.health import make_health_asgi, run_with_health
from zero_modbus_bridge.publisher import MqttPublisher
from zero_modbus_bridge.settings import (
    IgnoredUnitsSettings,
    ModbusSettings,
    MqttSettings,
)
from zero_modbus_bridge.stub import Stub

from zero_termodinamica.commands import modbus_commands
from zero_termodinamica.io import read_modbus_topics

BUFFER_SECONDS = 300


class RunCmd(IgnoredUnitsSettings, ModbusSettings, MqttSettings):
    mqtt_client_id: str = Field(default_factory=lambda: f"termodinamica-{token_hex(4)}")

    async def cli_cmd(self) -> None:
        broker = self.make_broker()
        all_topics = read_modbus_topics()
        topics = self.connected_topics(all_topics)
        bridge = ModbusBridge.from_settings(
            self,
            broker,
            topics,
            buffer_size=max(1, round(BUFFER_SECONDS / self.modbus_probe_interval))
            * len(topics),
        )
        # From every topic, so a misnamed heat-pump topic still fails startup
        commands = self.connected_commands(modbus_commands(all_topics))
        register_commands(broker, commands, bridge.write)
        await run_with_health(broker, bridge.run, make_health_asgi(broker, bridge))


class StubCmd(ModbusSettings):
    default_register_value: int = 20

    def cli_cmd(self) -> None:
        stub = Stub.from_settings(
            self, read_modbus_topics(), self.default_register_value
        )
        stub.run()


class AsyncApiCmd(BaseModel):
    title: str = "Termodinamica"
    version: str = "1.0.0"
    output_file: Annotated[
        CliPositionalArg[Path],
        Field(description="File to store the resulting asyncapi"),
    ]

    def cli_cmd(self) -> None:
        # Not under `faststream`, whose own handler would keep it out of the JSON.
        faststream_logger = logging.getLogger(f"{__name__}.faststream")
        broker = MQTTBroker("localhost:1883", logger=faststream_logger)
        spec = AsyncAPI(title=self.title, version=self.version)
        app = FastStream(broker, specification=spec, logger=faststream_logger)
        topics = read_modbus_topics()
        MqttPublisher.register_publishers(broker, topics)
        register_commands(broker, modbus_commands(topics), _spec_only)
        # FastStream keeps its publishers in a WeakSet; sorted, the committed spec is stable.
        result = json.dumps(
            app.schema.to_specification().to_jsonable(), indent=2, sort_keys=True
        )
        self.output_file.write_text(f"{result}\n")


async def _spec_only(command: ModbusCommand[Any], message: BaseModel) -> None:
    raise NotImplementedError("Only registered to document the command topics")


class ZeroTermodinamica(BaseSettings, cli_kebab_case=True):
    run: CliSubCommand[RunCmd]
    stub: CliSubCommand[StubCmd]
    generate_asyncapi: CliSubCommand[AsyncApiCmd]

    def cli_cmd(self) -> None:
        with contextlib.suppress(KeyboardInterrupt):
            CliApp.run_subcommand(self)
