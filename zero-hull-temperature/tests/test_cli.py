import asyncio
import json
import re
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiomqtt import Topic
from faststream.asgi import HttpHandler
from faststream.mqtt import MQTTBroker
from pydantic_settings import CliApp
from zero_modbus_bridge.bridge import ModbusBridge
from zero_modbus_bridge.settings import ModbusSettings

from zero_hull_temperature import cli
from zero_hull_temperature.bridge_relay import buffer_size_for
from zero_hull_temperature.cli import (
    ReadWithMqttCmd,
    RunCmd,
    StubCmd,
    ZeroHullTemperature,
    build_asyncapi,
)


def test_read_mqtt_no_skip():
    with patch("zero_hull_temperature.cli.ReadWithMqttCmd.cli_cmd") as mock_run_command:
        CliApp.run(
            ZeroHullTemperature,
            [
                "read-with-mqtt",
                "--modbus-host",
                "localhost",
                "--modbus-port",
                "502",
                "--mqtt-host",
                "localhost",
                "--mqtt-port",
                "1883",
            ],
            cli_exit_on_error=False,
        )
        mock_run_command.assert_called_once()


def test_read_mqtt_skip():
    with patch("zero_hull_temperature.cli.ReadSkipMqttCmd.cli_cmd") as mock_run_command:
        CliApp.run(
            ZeroHullTemperature,
            [
                "read-skip-mqtt",
                "--modbus-host",
                "localhost",
                "--modbus-port",
                "502",
            ],
            cli_exit_on_error=False,
        )
        mock_run_command.assert_called_once()


def test_asyncapi_payload_declares_timestamp():
    schemas = build_asyncapi()["components"]["schemas"]
    assert "TimeStamp" in schemas["HullTemperature"]["properties"]


def test_generate_asyncapi_writes_the_spec_to_the_file(tmp_path: Path):
    output_file = tmp_path / "hull-temperature.json"

    CliApp.run(
        ZeroHullTemperature,
        ["generate-asyncapi", str(output_file)],
        cli_exit_on_error=False,
    )

    text = output_file.read_text()
    assert text.endswith("}\n")
    assert json.loads(text)["info"]["title"] == "Hull Temperature"


def test_buffer_size_covers_five_minutes():
    assert buffer_size_for(probe_interval=10, topic_count=1) == 30


@pytest.fixture
def required_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODBUS_HOST", "localhost")
    monkeypatch.setenv("MODBUS_PORT", "502")
    monkeypatch.setenv("MQTT_HOST", "localhost")
    monkeypatch.setenv("MQTT_PORT", "1883")
    monkeypatch.delenv("MQTT_CLIENT_ID", raising=False)


@pytest.mark.usefixtures("required_env")
def test_read_with_mqtt_default_client_id():
    cmd = ReadWithMqttCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-[0-9a-f]{8}", cmd.mqtt_client_id)


@pytest.mark.usefixtures("required_env")
def test_read_with_mqtt_client_id_from_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = ReadWithMqttCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


@pytest.mark.usefixtures("required_env")
def test_run_default_client_id():
    cmd = RunCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-[0-9a-f]{8}", cmd.mqtt_client_id)


@pytest.mark.usefixtures("required_env")
def test_run_client_id_from_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = RunCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


@pytest.mark.usefixtures("required_env")
def test_stub_default_client_id():
    cmd = StubCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-stub-[0-9a-f]{8}", cmd.mqtt_client_id)


@pytest.mark.usefixtures("required_env")
def test_stub_client_id_from_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = StubCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


@pytest.mark.usefixtures("required_env")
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

    await RunCmd(_env_file=None).cli_cmd()

    [after_startup] = runs
    [bridge] = health_bridges
    assert after_startup == bridge.run


def _mqtt_client(messages: AsyncIterator[MagicMock]) -> AsyncMock:
    client = AsyncMock()
    client.__aenter__.return_value = client
    client.messages = messages
    return client


@pytest.mark.usefixtures("required_env")
async def test_stub_stops_following_the_topic_after_the_given_seconds():
    waiting = asyncio.Event()

    async def wait_for_messages() -> AsyncIterator[MagicMock]:
        waiting.set()
        await asyncio.Event().wait()
        yield MagicMock()

    client = _mqtt_client(wait_for_messages())
    with patch("zero_hull_temperature.stub.MqttClient", return_value=client):
        await StubCmd(_env_file=None, seconds=1).cli_cmd()

    assert waiting.is_set()
    assert asyncio.all_tasks() == {asyncio.current_task()}


@pytest.mark.usefixtures("required_env")
async def test_stub_switches_the_gateway_off_on_deactivate():
    cmd = StubCmd(_env_file=None)

    async def deactivate() -> AsyncIterator[MagicMock]:
        yield MagicMock(
            topic=Topic(cmd.activate_topic),
            payload=b'{"HullTemperatureMeasurementOn": {"Value": false}}',
        )

    client = _mqtt_client(deactivate())
    modbus = MagicMock()
    with (
        patch("zero_hull_temperature.stub.MqttClient", return_value=client),
        patch.object(ModbusSettings, "modbus_server", return_value=modbus),
    ):
        await cmd.cli_cmd()

    client.subscribe.assert_awaited_once_with(cmd.activate_topic)
    modbus.stop.assert_called_once()
