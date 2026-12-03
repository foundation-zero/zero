import re
from collections.abc import Awaitable, Callable
from unittest.mock import patch

import pytest
from faststream.asgi import HttpHandler
from faststream.mqtt import MQTTBroker
from pydantic_settings import CliApp
from zero_modbus_bridge.bridge import ModbusBridge

from zero_hull_temperature import cli
from zero_hull_temperature.cli import (
    ReadWithMqttCmd,
    RunCmd,
    StubCmd,
    ZeroHullTemperature,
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
    from zero_hull_temperature.cli import build_asyncapi

    schemas = build_asyncapi()["components"]["schemas"]
    assert "TimeStamp" in schemas["HullTemperature"]["properties"]


def test_buffer_size_covers_five_minutes():
    from zero_hull_temperature.bridge_relay import buffer_size_for

    assert buffer_size_for(probe_interval=10, topic_count=1) == 30


@pytest.fixture
def required_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MODBUS_HOST", "localhost")
    monkeypatch.setenv("MODBUS_PORT", "502")
    monkeypatch.setenv("MQTT_HOST", "localhost")
    monkeypatch.setenv("MQTT_PORT", "1883")
    monkeypatch.delenv("MQTT_CLIENT_ID", raising=False)


def test_read_with_mqtt_default_client_id(required_env: None):
    cmd = ReadWithMqttCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-[0-9a-f]{8}", cmd.mqtt_client_id)


def test_read_with_mqtt_client_id_from_env(
    required_env: None, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = ReadWithMqttCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


def test_run_default_client_id(required_env: None):
    cmd = RunCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-[0-9a-f]{8}", cmd.mqtt_client_id)


def test_run_client_id_from_env(required_env: None, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = RunCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


def test_stub_default_client_id(required_env: None):
    cmd = StubCmd(_env_file=None)
    assert re.fullmatch(r"hull-temperature-stub-[0-9a-f]{8}", cmd.mqtt_client_id)


def test_stub_client_id_from_env(required_env: None, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    cmd = StubCmd(_env_file=None)
    assert cmd.mqtt_client_id == "custom-id"


async def test_run_requires_the_gateway_for_health(
    required_env: None, monkeypatch: pytest.MonkeyPatch
):
    runs = []

    async def fake_run_with_health(
        broker: MQTTBroker,
        after_startup: Callable[[], Awaitable[None]],
        health: HttpHandler,
    ) -> None:
        runs.append(after_startup)

    health_bridges = []

    def fake_make_health_asgi(broker: MQTTBroker, bridge: ModbusBridge) -> None:
        health_bridges.append(bridge)

    monkeypatch.setattr(cli, "make_health_asgi", fake_make_health_asgi)

    monkeypatch.setattr(cli, "run_with_health", fake_run_with_health)

    await RunCmd(_env_file=None).cli_cmd()

    [after_startup] = runs
    [bridge] = health_bridges
    assert after_startup == bridge.run
