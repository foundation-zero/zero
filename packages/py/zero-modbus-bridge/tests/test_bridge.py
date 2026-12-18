import asyncio
import threading
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any, override
from unittest.mock import AsyncMock, MagicMock

import pytest
from pydantic import BaseModel
from structlog.testing import capture_logs
from zmqtt import (
    MQTTConnectError,
    MQTTDisconnectedError,
    MQTTPublishError,
    MQTTTimeoutError,
)

from tests.conftest import FloatModel
from zero_modbus_bridge.bridge import ModbusBridge
from zero_modbus_bridge.commands import ModbusCommand
from zero_modbus_bridge.io import AnnotationModbusTopic, ModbusField, ModbusTopic
from zero_modbus_bridge.publisher import MqttPublisher
from zero_modbus_bridge.reader import ModbusReader
from zero_modbus_bridge.settings import ModbusSettings
from zero_modbus_bridge.writer import ModbusWriter, RegisterWrite


@pytest.mark.asyncio
async def test_publisher_registers_and_publishes():
    mock_pub = MagicMock()
    mock_pub.publish = AsyncMock()
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = mock_pub

    topic = AnnotationModbusTopic(topic="test/p", model=FloatModel)
    pub = MqttPublisher(mock_broker, [topic])
    read_at = datetime(2026, 10, 13, 9, 30, tzinfo=UTC)
    await pub.publish("test/p", FloatModel(value=1), read_at)
    mock_pub.publish.assert_called_once_with(
        {"value": 1.0, "room": None, "TimeStamp": "2026-10-13T09:30:00Z"}
    )


@pytest.mark.asyncio
async def test_publisher_unknown_topic_noop():
    mock_broker = MagicMock()
    pub = MqttPublisher(mock_broker, [])
    await pub.publish("unknown", FloatModel(value=1), datetime.now(UTC))


@pytest.mark.asyncio
async def test_bridge_run_once_annotation():
    mock_modbus = MagicMock(host="127.0.0.1", port=502, is_open=False)

    def _open() -> bool:
        mock_modbus.is_open = True
        return True

    mock_modbus.open.side_effect = _open
    mock_modbus.read_holding_registers.return_value = [0x4248, 0x0000]

    mock_pub = MagicMock()
    mock_pub.publish = AsyncMock()
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = mock_pub

    topic = AnnotationModbusTopic(
        topic="test/b",
        model=FloatModel,
        start_register=3000,
    )
    bridge = ModbusBridge(
        ModbusReader(mock_modbus, [topic]),
        MqttPublisher(mock_broker, [topic]),
        [topic],
        buffer_size=10,
    )
    before = datetime.now(UTC)
    await bridge.run_once()
    after = datetime.now(UTC)

    mock_modbus.open.assert_called_once()
    mock_pub.publish.assert_called_once()
    body = mock_pub.publish.call_args.args[0]
    read_at = datetime.fromisoformat(body.pop("TimeStamp"))
    assert before <= read_at <= after
    assert body == {"value": 50.0, "room": None}


@pytest.mark.asyncio
async def test_bridge_run_once_skips_probe_when_connection_unavailable():
    mock_modbus = MagicMock(host="127.0.0.1", port=502, is_open=False)
    mock_modbus.open.return_value = False

    mock_pub = MagicMock()
    mock_pub.publish = AsyncMock()
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = mock_pub

    topic = AnnotationModbusTopic(topic="test/skip", model=FloatModel)
    bridge = ModbusBridge(
        ModbusReader(mock_modbus, [topic]),
        MqttPublisher(mock_broker, [topic]),
        [topic],
        buffer_size=10,
    )
    await bridge.run_once()

    mock_modbus.read_holding_registers.assert_not_called()
    mock_pub.publish.assert_not_called()


async def _bridge_from_settings(broker: MagicMock) -> ModbusBridge:
    settings = ModbusSettings(modbus_host="127.0.0.1", modbus_port=1502)
    topic = AnnotationModbusTopic(topic="test/r", model=FloatModel)
    return ModbusBridge.from_settings(settings, broker, [topic], buffer_size=10)


@pytest.mark.asyncio
async def test_bridge_initialization_registers_publishers():
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = MagicMock()

    await _bridge_from_settings(mock_broker)
    mock_broker.publisher.assert_called_once()


@pytest.mark.asyncio
async def test_bridge_run_calls_run_once_before_sleep(monkeypatch: pytest.MonkeyPatch):
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = MagicMock()
    topic = AnnotationModbusTopic(topic="test/r", model=FloatModel)

    bridge = ModbusBridge(
        ModbusReader(MagicMock(is_open=True), [topic]),
        MqttPublisher(mock_broker, [topic]),
        [topic],
        probe_interval=10,
        buffer_size=10,
    )
    bridge.run_once = AsyncMock(side_effect=RuntimeError("stop"))  # pyrefly: ignore[method-assign]
    sleep_mock = AsyncMock()
    monkeypatch.setattr("zero_modbus_bridge.bridge.asyncio.sleep", sleep_mock)

    with pytest.raises(RuntimeError, match="stop"):
        await bridge.run()

    bridge.run_once.assert_awaited_once()
    sleep_mock.assert_not_called()


@pytest.mark.asyncio
async def test_bridge_run_compensates_for_run_once_duration(
    monkeypatch: pytest.MonkeyPatch,
):
    mock_modbus = MagicMock(host="127.0.0.1", port=502, is_open=True)
    mock_broker = MagicMock()
    mock_broker.publisher.return_value = MagicMock()
    topic = AnnotationModbusTopic(topic="test/r", model=FloatModel)

    bridge = ModbusBridge(
        mock_modbus, mock_broker, [topic], probe_interval=1.0, buffer_size=10
    )
    bridge.run_once = AsyncMock(side_effect=[None, RuntimeError("stop")])  # pyrefly: ignore[method-assign]
    sleep_mock = AsyncMock()
    loop_mock = MagicMock()
    loop_mock.time = MagicMock(side_effect=[100.0, 100.4])

    monkeypatch.setattr("zero_modbus_bridge.bridge.asyncio.sleep", sleep_mock)
    monkeypatch.setattr(
        "zero_modbus_bridge.bridge.asyncio.get_running_loop", lambda: loop_mock
    )

    with pytest.raises(RuntimeError, match="stop"):
        await bridge.run()

    assert sleep_mock.await_count == 1
    await_args = sleep_mock.await_args
    assert await_args is not None
    assert await_args.args[0] == pytest.approx(0.6)


def _reader_yielding(topic: str, payload: BaseModel) -> MagicMock:
    reader = MagicMock()
    reader.ensure_open.return_value = True
    reader.read_all.return_value = [(topic, payload)]
    return reader


class RecordingPublisher:
    """Publisher whose broker can be switched between refusing and accepting."""

    def __init__(self) -> None:
        self.error: Exception | None = None
        self.accepted: list[tuple[str, BaseModel, datetime]] = []

    async def publish(self, topic: str, payload: BaseModel, read_at: datetime) -> None:
        if self.error is not None:
            raise self.error
        self.accepted.append((topic, payload, read_at))


def _bridge(
    publisher: RecordingPublisher, *, buffer_size: int = 10
) -> tuple[ModbusBridge, MagicMock]:
    reader = MagicMock()
    reader.ensure_open.return_value = True
    reader.read_all.return_value = list[tuple[str, Any]]()
    return ModbusBridge(reader, publisher, [], buffer_size=buffer_size), reader


def _probe_yields(reader: MagicMock, *values: float) -> None:
    reader.read_all.return_value = [("test/t", FloatModel(value=v)) for v in values]


@pytest.mark.parametrize(
    "error",
    [
        MQTTPublishError(0x83, "Implementation specific error", None),
        MQTTDisconnectedError("broker gone"),
        MQTTTimeoutError("no ack"),
    ],
)
@pytest.mark.asyncio
async def test_failed_publish_is_buffered_and_replayed_in_order(error: Exception):
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher)

    publisher.error = error
    _probe_yields(reader, 1)
    await bridge.run_once()
    _probe_yields(reader, 2)
    await bridge.run_once()
    _probe_yields(reader, 3)
    await bridge.run_once()

    assert publisher.accepted == []
    assert bridge.buffered_count == 3

    publisher.error = None
    _probe_yields(reader, 4)
    await bridge.run_once()

    assert [payload.value for _, payload, _ in publisher.accepted] == [1, 2, 3, 4]  # pyrefly: ignore[missing-attribute]
    assert bridge.buffered_count == 0
    assert bridge.dropped_count == 0


@pytest.mark.asyncio
async def test_partial_flush_keeps_order_and_never_resends():
    class FailsAfterTwo(RecordingPublisher):
        @override
        async def publish(
            self, topic: str, payload: BaseModel, read_at: datetime
        ) -> None:
            if len(self.accepted) == 2 and self.error is not None:
                raise self.error
            self.accepted.append((topic, payload, read_at))

    publisher = FailsAfterTwo()
    bridge, reader = _bridge(publisher)
    publisher.error = MQTTPublishError(0x83, "Implementation specific error", None)

    _probe_yields(reader, 1, 2, 3, 4)
    await bridge.run_once()

    assert [p.value for _, p, _ in publisher.accepted] == [1, 2]  # pyrefly: ignore[missing-attribute]
    assert bridge.buffered_count == 2

    publisher.error = None
    _probe_yields(reader, 5)
    await bridge.run_once()

    assert [p.value for _, p, _ in publisher.accepted] == [1, 2, 3, 4, 5]  # pyrefly: ignore[missing-attribute]
    assert bridge.buffered_count == 0


@pytest.mark.asyncio
async def test_replay_keeps_the_original_read_time():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher)

    publisher.error = MQTTPublishError(0x83, "Implementation specific error", None)
    _probe_yields(reader, 1)
    before = datetime.now(UTC)
    await bridge.run_once()
    after = datetime.now(UTC)

    publisher.error = None
    _probe_yields(reader)
    await bridge.run_once()

    ((_, _, read_at),) = publisher.accepted
    assert before <= read_at <= after
    assert read_at.tzinfo is not None


@pytest.mark.asyncio
async def test_oldest_dropped_when_buffer_is_full():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher, buffer_size=3)

    publisher.error = MQTTDisconnectedError("broker gone")
    for value in range(1, 6):
        _probe_yields(reader, value)
        await bridge.run_once()

    assert bridge.buffered_count == 3
    assert bridge.dropped_count == 2

    publisher.error = None
    _probe_yields(reader)
    await bridge.run_once()

    assert [payload.value for _, payload, _ in publisher.accepted] == [3, 4, 5]  # pyrefly: ignore[missing-attribute]


@pytest.mark.asyncio
async def test_recovery_probe_does_not_push_out_a_full_backlog():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher, buffer_size=3)

    publisher.error = MQTTDisconnectedError("broker gone")
    for value in range(1, 4):
        _probe_yields(reader, value)
        await bridge.run_once()

    publisher.error = None
    _probe_yields(reader, 4)
    await bridge.run_once()

    assert [payload.value for _, payload, _ in publisher.accepted] == [1, 2, 3, 4]  # pyrefly: ignore[missing-attribute]
    assert bridge.dropped_count == 0


@pytest.mark.asyncio
async def test_bridge_keeps_running_through_a_long_outage():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher, buffer_size=2)
    publisher.error = MQTTPublishError(0x83, "Implementation specific error", None)

    for value in range(50):
        _probe_yields(reader, value)
        await bridge.run_once()

    assert bridge.buffered_count == 2


@pytest.mark.asyncio
async def test_buffer_is_flushed_while_the_gateway_is_down():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher)

    publisher.error = MQTTPublishError(0x83, "Implementation specific error", None)
    _probe_yields(reader, 1)
    await bridge.run_once()

    publisher.error = None
    reader.ensure_open.return_value = False
    await bridge.run_once()

    assert bridge.buffered_count == 0
    assert len(publisher.accepted) == 1


@pytest.mark.asyncio
async def test_non_broker_error_still_propagates():
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher)
    publisher.error = ValueError("bug")
    _probe_yields(reader, 1)

    with pytest.raises(ValueError, match="bug"):
        await bridge.run_once()


@pytest.mark.asyncio
async def test_persistent_mqtt_error_still_propagates():
    """A persistent MQTT misconfig (auth/protocol) surfaces instead of buffering."""
    publisher = RecordingPublisher()
    bridge, reader = _bridge(publisher)
    publisher.error = MQTTConnectError(return_code=5)
    _probe_yields(reader, 1)

    with pytest.raises(MQTTConnectError):
        await bridge.run_once()


@pytest.mark.parametrize("size", [0, -1])
def test_buffer_size_must_be_positive(size: int):
    with pytest.raises(ValueError, match="buffer_size"):
        _bridge(RecordingPublisher(), buffer_size=size)


def test_from_address_applies_modbus_timeout(monkeypatch: pytest.MonkeyPatch):
    """A sub-second cadence caps each read so a stalled gateway can't overrun."""
    captured: dict[str, Any] = {}

    def fake_client(host: str, port: int, **kwargs: bool | float) -> MagicMock:
        captured.update(host=host, port=port, kwargs=kwargs)
        return MagicMock()

    monkeypatch.setattr("zero_modbus_bridge.bridge.ModbusClient", fake_client)
    ModbusBridge.from_address(
        "10.0.0.1", 502, MagicMock(), [], modbus_timeout=0.5, buffer_size=10
    )

    assert captured["kwargs"]["timeout"] == 0.5


def test_from_address_omits_timeout_by_default(monkeypatch: pytest.MonkeyPatch):
    """Without an explicit timeout we leave pyModbusTCP's own default in place."""
    captured: dict[str, Any] = {}

    def fake_client(host: str, port: int, **kwargs: bool | float) -> MagicMock:
        captured.update(kwargs=kwargs)
        return MagicMock()

    monkeypatch.setattr("zero_modbus_bridge.bridge.ModbusClient", fake_client)
    ModbusBridge.from_address("10.0.0.1", 502, MagicMock(), [], buffer_size=10)

    assert "timeout" not in captured["kwargs"]


def test_from_address_accepts_timeout_on_real_client():
    """The real ModbusClient accepts the timeout kwarg (no mock, no I/O)."""
    bridge = ModbusBridge.from_address(
        "10.0.0.1", 502, MagicMock(), [], modbus_timeout=0.5, buffer_size=10
    )
    assert isinstance(bridge, ModbusBridge)


@pytest.mark.asyncio
async def test_has_read_recently_until_three_probe_intervals_without_a_reading(
    monkeypatch: pytest.MonkeyPatch,
):
    now = 1000.0
    monkeypatch.setattr("zero_modbus_bridge.bridge.time.monotonic", lambda: now)
    bridge, reader = _bridge(RecordingPublisher())
    assert not bridge.has_read_recently()

    _probe_yields(reader, 1)
    await bridge.run_once()
    assert bridge.has_read_recently()

    reader.ensure_open.return_value = False
    await bridge.run_once()
    now += 30
    assert bridge.has_read_recently()
    now += 0.1
    assert not bridge.has_read_recently()


@pytest.mark.asyncio
async def test_a_probe_that_reads_nothing_is_not_a_reading():
    bridge, reader = _bridge(RecordingPublisher())
    _probe_yields(reader)

    await bridge.run_once()

    assert not bridge.has_read_recently()


class _First(BaseModel):
    value: Annotated[int | None, ModbusField(register=10)]


class _Second(BaseModel):
    value: Annotated[int | None, ModbusField(register=20)]


class _Switch(BaseModel):
    on: bool


def _switch_writes(message: _Switch) -> list[RegisterWrite]:
    return [(30, int(message.on))]


_SWITCH = ModbusCommand(
    topic="test/switch/set",
    model=_Switch,
    unit_id=7,
    to_writes=_switch_writes,
)


def _command_bridge(modbus: MagicMock, writer: ModbusWriter | None) -> ModbusBridge:
    topics: list[ModbusTopic[BaseModel]] = [
        AnnotationModbusTopic(topic="test/first", model=_First),
        AnnotationModbusTopic(topic="test/second", model=_Second),
    ]
    publisher = MagicMock()
    publisher.publish = AsyncMock()
    return ModbusBridge(
        ModbusReader(modbus, topics), publisher, topics, buffer_size=10, writer=writer
    )


@pytest.mark.asyncio
async def test_write_sends_command_to_its_unit():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.return_value = True

    await _command_bridge(modbus, ModbusWriter(modbus)).write(_SWITCH, _Switch(on=True))

    assert modbus.unit_id == 7
    modbus.write_single_register.assert_called_once_with(30, 1)


@pytest.mark.asyncio
async def test_failed_write_is_logged_not_raised():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.return_value = None

    with capture_logs() as logs:
        await _command_bridge(modbus, ModbusWriter(modbus)).write(
            _SWITCH, _Switch(on=True)
        )

    [entry] = logs
    assert entry == {
        "event": "Command not applied",
        "log_level": "error",
        "topic": "test/switch/set",
        "payload": '{"on":true}',
        "exc_info": True,
    }


@pytest.mark.asyncio
async def test_write_applied_recently_is_not_written_again():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.return_value = True
    bridge = _command_bridge(modbus, ModbusWriter(modbus))

    await bridge.write(_SWITCH, _Switch(on=True))
    await bridge.write(_SWITCH, _Switch(on=True))
    await bridge.write(_SWITCH, _Switch(on=False))

    assert modbus.write_single_register.call_args_list == [((30, 1),), ((30, 0),)]


@pytest.mark.asyncio
async def test_write_applied_before_rewrite_after_is_written_again():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.return_value = True
    bridge = _command_bridge(modbus, ModbusWriter(modbus))
    command = _SWITCH.model_copy(update={"rewrite_after": timedelta(0)})

    await bridge.write(command, _Switch(on=True))
    await bridge.write(command, _Switch(on=True))

    assert modbus.write_single_register.call_count == 2


@pytest.mark.asyncio
async def test_write_after_a_failed_one_is_written_again():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.side_effect = [True, None, True]
    bridge = _command_bridge(modbus, ModbusWriter(modbus))

    await bridge.write(_SWITCH, _Switch(on=True))
    await bridge.write(_SWITCH, _Switch(on=False))
    await bridge.write(_SWITCH, _Switch(on=True))

    assert modbus.write_single_register.call_args_list == [
        ((30, 1),),
        ((30, 0),),
        ((30, 1),),
    ]


@pytest.mark.asyncio
async def test_write_after_an_interrupted_one_is_written_again():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.side_effect = [True, RuntimeError, True]
    bridge = _command_bridge(modbus, ModbusWriter(modbus))

    await bridge.write(_SWITCH, _Switch(on=True))
    with pytest.raises(RuntimeError):
        await bridge.write(_SWITCH, _Switch(on=False))
    await bridge.write(_SWITCH, _Switch(on=True))

    assert modbus.write_single_register.call_count == 3


@pytest.mark.asyncio
async def test_write_after_the_gateway_was_unreachable_is_written_again():
    modbus = MagicMock(is_open=True)
    modbus.write_single_register.return_value = True
    bridge = _command_bridge(modbus, ModbusWriter(modbus))

    await bridge.write(_SWITCH, _Switch(on=True))
    modbus.is_open = False
    modbus.open.return_value = False
    await bridge.run_once()
    modbus.is_open = True
    await bridge.write(_SWITCH, _Switch(on=True))

    assert modbus.write_single_register.call_count == 2


@pytest.mark.asyncio
async def test_write_without_writer_raises():
    with pytest.raises(RuntimeError):
        await _command_bridge(MagicMock(is_open=True), None).write(
            _SWITCH, _Switch(on=True)
        )


@pytest.mark.asyncio
async def test_write_goes_between_two_topic_reads():
    calls: list[tuple[str, int]] = []
    first_read_started = threading.Event()
    release_first_read = threading.Event()

    def read(register: int, count: int) -> list[int]:
        calls.append(("read", register))
        if register == 10:
            first_read_started.set()
            release_first_read.wait(5)
        return [1]

    def write(register: int, value: int) -> bool:
        calls.append(("write", register))
        return True

    modbus = MagicMock(is_open=True)
    modbus.read_holding_registers.side_effect = read
    modbus.write_single_register.side_effect = write
    bridge = _command_bridge(modbus, ModbusWriter(modbus))

    async with asyncio.TaskGroup() as tasks:
        tasks.create_task(bridge.run_once())
        await asyncio.to_thread(first_read_started.wait, 5)
        tasks.create_task(bridge.write(_SWITCH, _Switch(on=True)))
        await asyncio.sleep(0.05)  # the write is queued behind the first topic
        release_first_read.set()

    assert calls == [("read", 10), ("write", 30), ("read", 20)]


@pytest.mark.asyncio
async def test_a_stopped_bridge_takes_no_more_modbus_calls():
    bridge = _command_bridge(MagicMock(is_open=True), None)
    run = asyncio.create_task(bridge.run())
    await asyncio.sleep(0.05)

    run.cancel()
    with pytest.raises(asyncio.CancelledError):
        await run

    with pytest.raises(RuntimeError, match="shutdown"):
        await bridge.run_once()
