import asyncio
import contextlib
import json
import logging
import re
from pathlib import Path
from secrets import token_hex
from typing import Annotated, Literal

from faststream.asgi import make_ping_asgi
from pydantic import BaseModel, Field
from pydantic_settings import (
    BaseSettings,
    CliApp,
    CliPositionalArg,
    CliSubCommand,
    SettingsConfigDict,
)
from zero_modbus_bridge.bridge import ModbusBridge
from zero_modbus_bridge.health import PING_TIMEOUT_SECONDS, run_with_health
from zero_modbus_bridge.io import ModbusTopic
from zero_modbus_bridge.settings import MqttSettings
from zero_modbus_bridge.stub import Stub

from zero_power_tags.io import (
    BridgeSpec,
    build_asyncapi,
    create_publisher,
    read_modbus_bridge_specs,
)

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)-8s | %(message)s"
)
logger = logging.getLogger(__name__)

dynamic_settings_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    env_nested_delimiter="__",
    env_prefix="",
    extra="allow",
)


_MAX_PORT = 65535


def _panel_field_key(panel: str, field: Literal["host", "port"]) -> str:
    """Env key for one gateway field (`10P0-1` → `host_10p0_1`)."""
    suffix = re.sub(r"[^a-z0-9]+", "_", panel.lower()).strip("_")
    return f"{field}_{suffix}"


class PowerTagsSettings(BaseSettings):
    model_config = dynamic_settings_config

    modbus_panels: dict[str, str] = {}

    def field_for(self, panel: str, field: Literal["host", "port"]) -> str | None:
        """Configured value for ``panel``'s ``field``, or None when unset."""
        return self.modbus_panels.get(_panel_field_key(panel, field))


class BridgeEndpoint(BaseModel):
    """Resolved gateway address for one bridge spec."""

    spec: BridgeSpec
    host: str
    port: int


def _parse_port(panel: str, port_raw: str) -> int:
    """Parse and range-check a configured port; raises on anything outside 1..65535."""
    port = int(port_raw)
    if not 1 <= port <= _MAX_PORT:
        raise ValueError(
            f"Invalid port {port} for panel {panel} ({_panel_field_key(panel, 'port')}): "
            f"must be between 1 and {_MAX_PORT}"
        )
    return port


def configured_modbus_ports(
    settings: PowerTagsSettings, specs: list[BridgeSpec]
) -> dict[str, int | None]:
    """Per-panel port override from `MODBUS_PANELS__port_<panel>`; None when unset."""
    return {
        spec.panel: _parse_port(spec.panel, port_raw)
        if (port_raw := settings.field_for(spec.panel, "port"))
        else None
        for spec in specs
    }


def deployed_specs(
    settings: PowerTagsSettings, specs: list[BridgeSpec]
) -> list[BridgeSpec]:
    """Specs whose panel has a gateway host configured, i.e. is deployed."""
    return [spec for spec in specs if settings.field_for(spec.panel, "host")]


def resolve_bridge_endpoints(
    settings: PowerTagsSettings, specs: list[BridgeSpec], default_port: int
) -> list[BridgeEndpoint]:
    """Resolve gateway addresses for the panels that have a ``host_<PANEL>`` set."""
    configured = deployed_specs(settings, specs)
    configured_panels = {spec.panel for spec in configured}
    skipped = sorted(
        spec.panel for spec in specs if spec.panel not in configured_panels
    )
    if skipped:
        logger.warning(
            f"Skipping panels with no configured gateway host: {', '.join(skipped)}"
        )
    if not configured:
        raise ValueError("No Modbus gateway hosts configured for any panel")

    ports = configured_modbus_ports(settings, configured)
    return [
        BridgeEndpoint(
            spec=spec,
            host=host,
            port=port if (port := ports[spec.panel]) is not None else default_port,
        )
        for spec in configured
        if (host := settings.field_for(spec.panel, "host")) is not None
    ]


def stub_ports(
    settings: PowerTagsSettings, specs: list[BridgeSpec], base_port: int
) -> dict[str, int]:
    """Local ports for the stub servers.

    Honors explicit `MODBUS_PANELS__port_<panel>` overrides; panels without one
    are spread over consecutive ports starting at base_port so the servers can
    coexist on a single machine.
    """
    configured = configured_modbus_ports(settings, specs)
    resolved: dict[str, int] = {}
    for index, spec in enumerate(specs):
        override = configured[spec.panel]
        resolved[spec.panel] = override if override is not None else base_port + index
    return resolved


def local_topic_groups(
    settings: PowerTagsSettings, specs: list[BridgeSpec], base_port: int
) -> list[tuple[list[ModbusTopic[BaseModel]], int]]:
    """One `(topics, port)` group per panel, ready for the local stub servers."""
    ports = stub_ports(settings, specs, base_port)
    return [(spec.topics, ports[spec.panel]) for spec in specs]


BUFFER_SECONDS = 300


def buffer_size_for(probe_interval: float, topic_count: int) -> int:
    """Readings one bridge produces in ``BUFFER_SECONDS`` of probing."""
    return max(1, round(BUFFER_SECONDS / probe_interval)) * topic_count


class RunCmd(MqttSettings):
    mqtt_client_id: str = Field(default_factory=lambda: f"power-tags-{token_hex(4)}")
    modbus_port: int = 502
    modbus_probe_interval: int = 1

    async def cli_cmd(self) -> None:
        broker = self.make_broker()
        specs = read_modbus_bridge_specs()
        endpoints = resolve_bridge_endpoints(
            PowerTagsSettings(), specs, self.modbus_port
        )
        publisher = create_publisher(broker, specs)
        bridges = [
            ModbusBridge.from_address(
                endpoint.host,
                endpoint.port,
                publisher,
                endpoint.spec.topics,
                self.modbus_probe_interval,
                # 1s cadence: cap each read below the interval.
                modbus_timeout=0.5,
                buffer_size=buffer_size_for(
                    self.modbus_probe_interval, len(endpoint.spec.topics)
                ),
            )
            for endpoint in endpoints
        ]
        logger.info(
            "Starting %d modbus bridge(s): %s",
            len(bridges),
            ", ".join(f"{e.spec.panel}→{e.host}:{e.port}" for e in endpoints),
        )

        async def run_bridges() -> None:
            async with asyncio.TaskGroup() as task_group:
                for bridge in bridges:
                    task_group.create_task(bridge.run())

        # The gateways are optional: one unreachable gateway out of many must
        # not make the pod not ready. The bridges log it.
        health = make_ping_asgi(
            broker, timeout=PING_TIMEOUT_SECONDS, include_in_schema=False
        )
        await run_with_health(broker, run_bridges, health)


class StubCmd(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    modbus_port: int = 502
    default_register_value: float = 0.0

    def cli_cmd(self) -> None:
        settings = PowerTagsSettings()
        specs = read_modbus_bridge_specs()
        # Serve only the deployed panels so their pinned ports line up with the
        # run bridges; with no panels configured (local dev) serve every panel.
        served = deployed_specs(settings, specs) or specs
        stub = Stub.from_topic_groups(
            local_topic_groups(settings, served, self.modbus_port),
            default_value=0,
            float_default=self.default_register_value,
        )
        for server in stub.servers:
            logger.info("Stub serving on %s:%d", server.host, server.port)
        stub.run()


class TuiCmd(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    modbus_port: int = 502
    default_register_value: float = 0.0

    def cli_cmd(self) -> None:
        # textual comes with zero-modbus-bridge's optional `tui` extra
        from zero_modbus_bridge.tui import run_tui  # noqa: PLC0415

        specs = read_modbus_bridge_specs()
        run_tui(
            local_topic_groups(PowerTagsSettings(), specs, self.modbus_port),
            default_value=0,
            float_default=self.default_register_value,
        )


class AsyncApiCmd(BaseSettings):
    title: str = "Power Tags"
    version: str = "1.0.0"
    output_file: Annotated[
        CliPositionalArg[Path],
        Field(description="File to store the resulting asyncapi"),
    ]

    def cli_cmd(self) -> None:
        # FastStream derives specs from publishers registered on a broker,
        # so generate-asyncapi registers the same publisher shape as run.
        with self.output_file.open("w") as result_file:
            json.dump(
                build_asyncapi(self.title, self.version),
                result_file,
                indent=2,
                ensure_ascii=False,
                # FastStream keeps its publishers in a WeakSet; sorted, the committed spec is stable.
                sort_keys=True,
            )


class ZeroPowerTags(BaseSettings, cli_kebab_case=True):
    model_config = dynamic_settings_config

    run: CliSubCommand[RunCmd]
    stub: CliSubCommand[StubCmd]
    tui: CliSubCommand[TuiCmd]
    generate_asyncapi: CliSubCommand[AsyncApiCmd]

    def cli_cmd(self) -> None:
        with contextlib.suppress(KeyboardInterrupt):
            CliApp.run_subcommand(self)
