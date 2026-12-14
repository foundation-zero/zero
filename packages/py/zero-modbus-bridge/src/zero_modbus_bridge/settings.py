"""Settings for the MQTT broker and the Modbus gateway, from the environment or ``.env``."""

import logging
from secrets import token_hex
from typing import Annotated, Any

from faststream.mqtt import ReconnectConfig
from faststream.security import SASLPlaintext
from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from pyModbusTCP.client import ModbusClient
from pyModbusTCP.server import DataHandler, ModbusServer

from zero_modbus_bridge.commands import ModbusCommand
from zero_modbus_bridge.io import ModbusTopic
from zero_modbus_bridge.mqtt import RecoveringBroker, exit_with_reason

logger = logging.getLogger(__name__)

model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    env_nested_delimiter="__",
    env_prefix="",
    extra="ignore",
)


class MqttSettings(BaseSettings):
    """The MQTT broker's address and credentials."""

    model_config = model_config

    mqtt_host: str
    mqtt_port: int
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_client_id: str = Field(default_factory=lambda: f"modbus-bridge-{token_hex(4)}")

    def make_broker(self, **extra: Any) -> RecoveringBroker:
        """A broker that rides out broker outages; ``extra`` overrides the defaults."""

        async def exit_on_give_up() -> None:
            exit_with_reason("mqtt: client gave up reconnecting")

        kwargs: dict[str, Any] = {
            # Retry for as long as it takes, at most 30 s apart, so we are back
            # within about 30 s of the broker.
            "reconnect": ReconnectConfig(max_attempts=None, max_delay=30.0),
            # 60 s races RabbitMQ's keepalive window.
            "keepalive": 15,
            "on_connection_recovery_failed": exit_on_give_up,
            **extra,
        }
        kwargs["client_id"] = self.mqtt_client_id
        if self.mqtt_username and self.mqtt_password:
            kwargs["security"] = SASLPlaintext(self.mqtt_username, self.mqtt_password)
        return RecoveringBroker(f"{self.mqtt_host}:{self.mqtt_port}", **kwargs)


class ModbusSettings(BaseSettings):
    """The Modbus gateway's address, and how often the bridge reads it."""

    model_config = model_config

    modbus_host: str
    modbus_port: int
    modbus_probe_interval: int = 10

    def modbus_client(self) -> ModbusClient:
        """A client for the gateway; its user opens the connection."""
        return ModbusClient(self.modbus_host, self.modbus_port, auto_open=False)

    def modbus_server(self, data_handler: DataHandler | None = None) -> ModbusServer:
        """A server on the gateway's address, serving ``data_handler``'s registers."""
        return ModbusServer(
            self.modbus_host, self.modbus_port, no_block=True, data_hdl=data_handler
        )


class IgnoredUnitsSettings(BaseSettings):
    """Modbus units a bridge neither polls nor commands.

    The bridge applies them by passing its topics and commands through
    ``connected_topics`` and ``connected_commands``.
    """

    model_config = model_config

    # Units left off the bus: each register on a missing unit costs a gateway
    # timeout, so polling them stalls every probe.
    modbus_ignore_units: Annotated[
        list[Annotated[int, Field(ge=1, le=247)]], NoDecode
    ] = Field(
        default_factory=list,
        description="Comma-separated Modbus unit ids not to poll or command.",
    )

    @field_validator("modbus_ignore_units", mode="before")
    @classmethod
    def _split_units(cls, units: Any) -> Any:
        if isinstance(units, str):
            # The environment gives "32,33"; the CLI joins its flags as "[32,33]".
            return [unit for unit in units.strip("[]").split(",") if unit.strip()]
        return units

    def connected_topics[T: ModbusTopic[BaseModel]](self, topics: list[T]) -> list[T]:
        """``topics`` less those on ignored units; logs what it leaves out."""
        if not self.modbus_ignore_units:
            return topics
        ignored = set(self.modbus_ignore_units)
        connected = [topic for topic in topics if topic.unit_id not in ignored]
        if not connected:
            raise ValueError(
                f"Every topic is on an ignored unit {sorted(ignored)}: nothing to poll"
            )
        logger.info(
            "Ignoring Modbus units %s: not polling %s",
            sorted(ignored),
            [topic.topic for topic in topics if topic.unit_id in ignored],
        )
        if unknown := ignored - {topic.unit_id for topic in topics}:
            logger.warning("Ignored Modbus units %s have no topics", sorted(unknown))
        return connected

    def connected_commands(
        self, commands: list[ModbusCommand[Any]]
    ) -> list[ModbusCommand[Any]]:
        """``commands`` less those on ignored units; logs what it leaves out."""
        ignored = set(self.modbus_ignore_units)
        if dropped := [c.topic for c in commands if c.unit_id in ignored]:
            logger.info(
                "Ignoring Modbus units %s: not offering %s", sorted(ignored), dropped
            )
        return [command for command in commands if command.unit_id not in ignored]
