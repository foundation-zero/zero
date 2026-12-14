import logging
import re

import pytest
from pydantic import ValidationError
from pydantic_settings import CliApp

from tests.conftest import UintModel
from zero_modbus_bridge.commands import ModbusCommand
from zero_modbus_bridge.io import AnnotationModbusTopic
from zero_modbus_bridge.mqtt import RecoveringBroker
from zero_modbus_bridge.settings import (
    IgnoredUnitsSettings,
    ModbusSettings,
    MqttSettings,
)
from zero_modbus_bridge.writer import RegisterWrite


@pytest.fixture(autouse=True)
def _mqtt_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_HOST", "localhost")
    monkeypatch.setenv("MQTT_PORT", "1883")
    monkeypatch.delenv("MQTT_CLIENT_ID", raising=False)


def test_mqtt_client_id_default():
    settings = MqttSettings(_env_file=None)
    assert re.fullmatch(r"modbus-bridge-[0-9a-f]{8}", settings.mqtt_client_id)


def test_mqtt_client_id_from_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("MQTT_CLIENT_ID", "custom-id")
    settings = MqttSettings(_env_file=None)
    assert settings.mqtt_client_id == "custom-id"


def test_broker_rides_out_outages():
    broker = MqttSettings(_env_file=None).make_broker()
    kwargs = broker._connection_kwargs
    assert isinstance(broker, RecoveringBroker)
    assert kwargs["reconnect"].max_attempts is None
    assert kwargs["reconnect"].max_delay == 30.0
    assert kwargs["keepalive"] == 15


def test_broker_defaults_can_be_overridden():
    broker = MqttSettings(_env_file=None).make_broker(keepalive=30)
    assert broker._connection_kwargs["keepalive"] == 30


def _topic(name: str, unit_id: int) -> AnnotationModbusTopic[UintModel]:
    return AnnotationModbusTopic(topic=name, model=UintModel, unit_id=unit_id)


@pytest.fixture
def _modbus_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("MODBUS_IGNORE_UNITS", raising=False)


@pytest.mark.usefixtures("_modbus_env")
@pytest.mark.parametrize(
    ("env", "units"),
    [("", []), ("32", [32]), ("32,33,34", [32, 33, 34]), (" 32, 33 ", [32, 33])],
)
def test_ignore_units_from_env(
    monkeypatch: pytest.MonkeyPatch, env: str, units: list[int]
):
    monkeypatch.setenv("MODBUS_IGNORE_UNITS", env)
    assert IgnoredUnitsSettings(_env_file=None).modbus_ignore_units == units


@pytest.mark.usefixtures("_modbus_env")
def test_ignore_units_default_to_none():
    assert IgnoredUnitsSettings(_env_file=None).modbus_ignore_units == []


@pytest.mark.usefixtures("_modbus_env")
@pytest.mark.parametrize(
    "args",
    [
        ["--modbus-ignore-units=32,33"],
        ["--modbus-ignore-units=32", "--modbus-ignore-units=33"],
    ],
)
def test_ignore_units_from_cli(args: list[str]):
    class Cmd(IgnoredUnitsSettings, cli_kebab_case=True):
        pass

    assert CliApp.run(Cmd, args).modbus_ignore_units == [32, 33]


@pytest.mark.usefixtures("_modbus_env")
@pytest.mark.parametrize("env", ["32,ac", "0", "248"])
def test_ignore_units_rejects_what_is_no_unit_id(
    monkeypatch: pytest.MonkeyPatch, env: str
):
    monkeypatch.setenv("MODBUS_IGNORE_UNITS", env)
    with pytest.raises(ValidationError):
        IgnoredUnitsSettings(_env_file=None)


def test_connected_topics_keeps_everything_by_default():
    topics = [_topic("a", 32), _topic("b", 35)]
    settings = IgnoredUnitsSettings(_env_file=None)

    assert settings.connected_topics(topics) == topics


def test_connected_topics_leaves_out_ignored_units(caplog: pytest.LogCaptureFixture):
    topics = [_topic("a", 32), _topic("b", 33), _topic("c", 35)]
    settings = IgnoredUnitsSettings(_env_file=None, modbus_ignore_units=[32, 33])

    with caplog.at_level(logging.INFO):
        connected = settings.connected_topics(topics)

    assert [topic.topic for topic in connected] == ["c"]
    assert "Ignoring Modbus units [32, 33]: not polling ['a', 'b']" in caplog.text


def test_connected_topics_warns_about_units_without_topics(
    caplog: pytest.LogCaptureFixture,
):
    settings = IgnoredUnitsSettings(_env_file=None, modbus_ignore_units=[32, 99])

    settings.connected_topics([_topic("a", 32), _topic("b", 35)])

    assert "Ignored Modbus units [99] have no topics" in caplog.text


def test_connected_topics_refuses_to_ignore_everything():
    settings = IgnoredUnitsSettings(_env_file=None, modbus_ignore_units=[32])

    with pytest.raises(ValueError, match="nothing to poll"):
        settings.connected_topics([_topic("a", 32)])


def _command(name: str, unit_id: int) -> ModbusCommand[UintModel]:
    def no_writes(_message: UintModel) -> list[RegisterWrite]:
        return []

    return ModbusCommand(
        topic=name, model=UintModel, unit_id=unit_id, to_writes=no_writes
    )


def test_connected_commands_leaves_out_ignored_units(
    caplog: pytest.LogCaptureFixture,
):
    commands = [_command("a/set", 32), _command("b/set", 35)]
    settings = IgnoredUnitsSettings(_env_file=None, modbus_ignore_units=[35])

    with caplog.at_level(logging.INFO):
        connected = settings.connected_commands(commands)

    assert [command.topic for command in connected] == ["a/set"]
    assert "Ignoring Modbus units [35]: not offering ['b/set']" in caplog.text


def test_plain_modbus_settings_have_no_ignored_units(monkeypatch: pytest.MonkeyPatch):
    """Bridges that do not filter their topics must not take the setting."""
    monkeypatch.setenv("MODBUS_IGNORE_UNITS", "32")
    settings = ModbusSettings(_env_file=None, modbus_host="h", modbus_port=502)

    assert not hasattr(settings, "modbus_ignore_units")
