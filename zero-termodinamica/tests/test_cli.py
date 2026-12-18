import json
import os
from collections.abc import Awaitable, Callable, Sequence
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from faststream.asgi import HttpHandler
from faststream.mqtt import MQTTBroker
from pydantic import BaseModel
from pydantic_settings import CliApp
from zero_modbus_bridge.bridge import ModbusBridge
from zero_modbus_bridge.commands import CommandWrite, ModbusCommand
from zero_modbus_bridge.io import ModbusTopic
from zero_modbus_bridge.settings import ModbusSettings

from zero_termodinamica import cli
from zero_termodinamica.cli import RunCmd, StubCmd, ZeroTermodinamica
from zero_termodinamica.io import read_modbus_topics


def test_run_cmd_from_env():
    """Test that ZeroTermodinamica run command picks up settings from env and calls the subcommand."""
    os.environ["MODBUS_HOST"] = "127.0.0.1"
    os.environ["MODBUS_PORT"] = "502"
    os.environ["MQTT_HOST"] = "localhost"
    os.environ["MQTT_PORT"] = "1883"

    try:
        with patch("zero_termodinamica.cli.RunCmd.cli_cmd") as mock_run_command:
            CliApp.run(
                ZeroTermodinamica,
                ["run"],
            )
            instance = mock_run_command.call_args[0][0]
            assert instance.modbus_host == "127.0.0.1"
            assert instance.mqtt_port == 1883
    finally:
        for key in [
            "MODBUS_HOST",
            "MODBUS_PORT",
            "MQTT_HOST",
            "MQTT_PORT",
        ]:
            if key in os.environ:
                del os.environ[key]


def test_stub_cmd_from_env():
    """Test that ZeroTermodinamica stub command picks up settings from env and calls the subcommand."""
    os.environ["MODBUS_HOST"] = "127.0.0.1"
    os.environ["MODBUS_PORT"] = "502"
    os.environ["DEFAULT_REGISTER_VALUE"] = "42"

    try:
        with patch("zero_termodinamica.cli.StubCmd.cli_cmd") as mock_stub_command:
            CliApp.run(
                ZeroTermodinamica,
                ["stub"],
            )
            assert mock_stub_command.call_count == 1
            instance = mock_stub_command.call_args[0][0]
            assert instance.modbus_host == "127.0.0.1"
            assert instance.modbus_port == 502
            assert instance.default_register_value == 42
    finally:
        for key in ["MODBUS_HOST", "MODBUS_PORT", "DEFAULT_REGISTER_VALUE"]:
            if key in os.environ:
                del os.environ[key]


def test_stub_cmd_from_args():
    """Test that ZeroTermodinamica.stub calls StubCmd.cli_cmd with expected arguments."""
    with patch("zero_termodinamica.cli.StubCmd.cli_cmd") as mock_stub_command:
        CliApp.run(
            ZeroTermodinamica,
            [
                "stub",
                "--modbus-host=192.168.1.1",
                "--modbus-port=1502",
                "--default-register-value=100",
            ],
        )
        assert mock_stub_command.call_count == 1
        stub_cmd: StubCmd = mock_stub_command.call_args[0][0]
        assert stub_cmd.modbus_host == "192.168.1.1"
        assert stub_cmd.modbus_port == 1502
        assert stub_cmd.default_register_value == 100


def test_run_cmd_from_args():
    """Test that ZeroTermodinamica.run calls RunCmd.cli_cmd with expected arguments."""
    with patch("zero_termodinamica.cli.RunCmd.cli_cmd") as mock_run_command:
        CliApp.run(
            ZeroTermodinamica,
            [
                "run",
                "--modbus-host=192.168.1.1",
                "--modbus-port=1502",
                "--mqtt-host=localhost",
                "--mqtt-port=1884",
            ],
        )
        assert mock_run_command.call_count == 1
        run_cmd: RunCmd = mock_run_command.call_args[0][0]
        assert run_cmd.modbus_host == "192.168.1.1"
        assert run_cmd.modbus_port == 1502
        assert run_cmd.mqtt_host == "localhost"
        assert run_cmd.mqtt_port == 1884


def test_stub_cmd_serves_termodinamica_topics():
    """Test that StubCmd.cli_cmd starts a stub serving the termodinamica topics."""
    stub_cmd = StubCmd(
        modbus_host="127.0.0.1", modbus_port=502, default_register_value=7
    )

    with patch("zero_termodinamica.cli.Stub") as mock_stub:
        stub_cmd.cli_cmd()

    settings, topics, default_value = mock_stub.from_settings.call_args.args
    assert settings is stub_cmd
    assert [topic.topic for topic in topics] == [
        topic.topic for topic in read_modbus_topics()
    ]
    assert default_value == 7
    mock_stub.from_settings.return_value.run.assert_called_once_with()


async def test_run_requires_the_gateway_for_health(monkeypatch: pytest.MonkeyPatch):
    runs = []

    async def fake_run_with_health(
        _broker: MQTTBroker,
        after_startup: Callable[[], Awaitable[None]],
        _health: HttpHandler,
    ) -> None:
        runs.append(after_startup)

    health_bridges = []

    def fake_make_health_asgi(_broker: MQTTBroker, bridge: ModbusBridge) -> None:
        health_bridges.append(bridge)

    monkeypatch.setattr(cli, "make_health_asgi", fake_make_health_asgi)

    monkeypatch.setattr(cli, "run_with_health", fake_run_with_health)

    await RunCmd(
        _env_file=None,
        modbus_host="127.0.0.1",
        modbus_port=502,
        mqtt_host="localhost",
        mqtt_port=1883,
    ).cli_cmd()

    [after_startup] = runs
    [bridge] = health_bridges
    assert after_startup == bridge.run


@pytest.mark.parametrize(
    ("ignored", "commands"),
    [
        ([], ["termodinamica/heat-pump/set"]),
        ([32, 33, 34], ["termodinamica/heat-pump/set"]),
        ([35], []),
    ],
)
async def test_run_leaves_ignored_units_alone(
    monkeypatch: pytest.MonkeyPatch, ignored: list[int], commands: list[str]
):
    polled_topics: list[ModbusTopic[BaseModel]] = []
    from_settings = cli.ModbusBridge.from_settings

    def capture_topics(
        settings: ModbusSettings,
        broker: MQTTBroker,
        topics: Sequence[ModbusTopic[BaseModel]],
        *,
        buffer_size: int,
    ) -> ModbusBridge:
        polled_topics.extend(topics)
        return from_settings(settings, broker, topics, buffer_size=buffer_size)

    registered_commands: list[ModbusCommand[Any]] = []

    def capture_commands(
        _broker: MQTTBroker,
        modbus_commands: list[ModbusCommand[Any]],
        _write: CommandWrite,
    ) -> None:
        registered_commands.extend(modbus_commands)

    async def fake_run_with_health(
        _broker: MQTTBroker,
        _after_startup: Callable[[], Awaitable[None]],
        _health: HttpHandler,
    ) -> None:
        pass

    monkeypatch.setattr(cli.ModbusBridge, "from_settings", capture_topics)
    monkeypatch.setattr(cli, "register_commands", capture_commands)
    monkeypatch.setattr(cli, "run_with_health", fake_run_with_health)

    await RunCmd(
        _env_file=None,
        modbus_host="127.0.0.1",
        modbus_port=502,
        mqtt_host="localhost",
        mqtt_port=1883,
        modbus_ignore_units=ignored,
    ).cli_cmd()

    all_topics = read_modbus_topics()
    assert {topic.unit_id for topic in all_topics} >= set(ignored)
    assert [topic.topic for topic in polled_topics] == [
        topic.topic for topic in all_topics if topic.unit_id not in ignored
    ]
    assert [command.topic for command in registered_commands] == commands


def test_generate_asyncapi_writes_the_spec_to_the_file(tmp_path: Path):
    output_file = tmp_path / "termodinamica.json"

    CliApp.run(
        ZeroTermodinamica,
        ["generate-asyncapi", str(output_file)],
        cli_exit_on_error=False,
    )

    text = output_file.read_text()
    assert text.endswith("}\n")
    assert json.loads(text)["info"]["title"] == "Termodinamica"
