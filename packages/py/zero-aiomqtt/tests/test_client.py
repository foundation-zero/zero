import asyncio
import os
from typing import TYPE_CHECKING, Any, NoReturn, Self, cast

import aiomqtt
import pytest
from aiomqtt.exceptions import MqttConnectError
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode
from paho.mqtt.subscribeoptions import SubscribeOptions
from structlog.testing import capture_logs

from zero_aiomqtt import KEEPALIVE_SECONDS, Client, exit_with_reason

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Callable
    from pathlib import Path
    from types import TracebackType

    from aiomqtt.types import PayloadType, SubscribeTopic

UNREACHABLE = aiomqtt.MqttError("[Errno 111] Connection refused")
NOT_AUTHORIZED = MqttConnectError(ReasonCode(PacketTypes.CONNACK, identifier=135))
LOST = aiomqtt.MqttError("Disconnected during message iteration")


class ProcessExitError(Exception):
    pass


class FakeConnection:
    """One connection to the fake broker, driven by the test."""

    timeout = 10.0

    def __init__(
        self,
        *,
        connect_error: Exception | None = None,
        hangs: bool = False,
        silent: bool = False,
        subscribe_error: Exception | None = None,
        subscribe_gate: asyncio.Event | None = None,
    ) -> None:
        self.connect_error = connect_error
        self.hangs = hangs
        self.silent = silent
        self.subscribe_error = subscribe_error
        self.subscribe_gate = subscribe_gate
        self.unsubscribe_error: Exception | None = None
        self.exit_error: Exception | None = None
        self.exited = False
        self.subscribed: list[tuple[SubscribeTopic, int, SubscribeOptions | None]] = []
        self.unsubscribed: list[str | list[str]] = []
        self.published: list[tuple[str, PayloadType]] = []
        self._inbox: asyncio.Queue[aiomqtt.Message | Exception] = asyncio.Queue()

    def deliver(self, topic: str, payload: bytes) -> None:
        self._inbox.put_nowait(
            aiomqtt.Message(topic, payload, 0, retain=False, mid=1, properties=None)
        )

    def drop(self) -> None:
        self._inbox.put_nowait(LOST)

    async def __aenter__(self) -> Self:
        if self.hangs:
            await asyncio.Event().wait()
        if self.connect_error is not None:
            raise self.connect_error
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.exited = True
        if exc_type is asyncio.CancelledError and self.exit_error is not None:
            raise self.exit_error

    async def subscribe(
        self,
        topic: SubscribeTopic,
        qos: int = 0,
        options: SubscribeOptions | None = None,
        *_args: object,
        **_kwargs: object,
    ) -> tuple[int, ...]:
        self.subscribed.append((topic, qos, options))
        if self.subscribe_gate is not None:
            await self.subscribe_gate.wait()
        if self.subscribe_error is not None:
            raise self.subscribe_error
        return (qos,)

    async def unsubscribe(
        self, topic: str | list[str], *_args: object, **_kwargs: object
    ) -> None:
        self.unsubscribed.append(topic)
        if self.unsubscribe_error is not None:
            raise self.unsubscribe_error

    async def publish(
        self,
        topic: str,
        payload: PayloadType = None,
        *_args: object,
        **_kwargs: object,
    ) -> None:
        if self.silent:
            await asyncio.Event().wait()
        self.published.append((topic, payload))

    @property
    def messages(self) -> AsyncIterator[aiomqtt.Message]:
        return self._iterate()

    async def _iterate(self) -> AsyncIterator[aiomqtt.Message]:
        while True:
            item = await self._inbox.get()
            if isinstance(item, Exception):
                raise item
            yield item


class FakeBroker:
    """Answers each connection attempt with the next outcome; then hangs."""

    def __init__(self, *outcomes: Exception | FakeConnection) -> None:
        self.outcomes = list(outcomes)
        self.attempts: list[tuple[str, dict[str, Any]]] = []

    def new_client(self, hostname: str, **kwargs: Any) -> aiomqtt.Client:
        self.attempts.append((hostname, kwargs))
        outcome = self.outcomes.pop(0) if self.outcomes else FakeConnection(hangs=True)
        if isinstance(outcome, Exception):
            outcome = FakeConnection(connect_error=outcome)
        return cast("aiomqtt.Client", outcome)


class Harness:
    """A client on a fake broker, with a clock that only moves when it sleeps."""

    def __init__(self, broker: FakeBroker, **kwargs: Any) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []
        self.exit_reasons: list[str] = []
        self.client = Client(
            "broker",
            new_client=broker.new_client,
            sleep=self._sleep,
            clock=lambda: self.now,
            exit_process=self._exit,
            **kwargs,
        )

    async def _sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds
        await asyncio.sleep(0)

    def _exit(self, reason: str) -> NoReturn:
        self.exit_reasons.append(reason)
        raise ProcessExitError(reason)


async def until(condition: Callable[[], bool]) -> None:
    for _ in range(1000):
        if condition():
            return
        await asyncio.sleep(0)
    pytest.fail("The condition never held")


async def test_enters_with_the_broker_down_and_connects_later():
    broker = FakeBroker(UNREACHABLE, UNREACHABLE, FakeConnection())
    harness = Harness(broker)

    async with harness.client as client:
        assert not client.connected
        await until(lambda: client.connected)

    assert harness.sleeps == [1, 2]


async def test_connected_until_the_connection_drops_and_after_it_is_back():
    connection = FakeConnection()
    broker = FakeBroker(connection, FakeConnection())
    harness = Harness(broker)

    async with harness.client as client:
        await until(lambda: client.connected)
        connection.drop()
        await until(lambda: not client.connected)
        await until(lambda: client.connected)

    assert not client.connected


async def test_resubscribes_after_every_connect():
    first, second = FakeConnection(), FakeConnection()
    harness = Harness(FakeBroker(first, second))

    async with harness.client as client:
        assert await client.subscribe("sensors/#", qos=1) is None
        await until(lambda: client.connected)
        assert await client.subscribe("alarms/#") == (0,)
        first.drop()
        await until(lambda: bool(second.subscribed))

    assert first.subscribed == [("sensors/#", 1, None), ("alarms/#", 0, None)]
    assert second.subscribed == [("sensors/#", 1, None), ("alarms/#", 0, None)]


NO_LOCAL = SubscribeOptions(qos=1, noLocal=True)


async def test_a_drop_while_resubscribing_reconnects_at_once():
    unanswered = FakeConnection(subscribe_gate=asyncio.Event())
    second = FakeConnection()
    harness = Harness(FakeBroker(unanswered, second))

    async with harness.client as client:
        await client.subscribe("a")
        await until(lambda: bool(unanswered.subscribed))
        unanswered.drop()
        await until(lambda: client.connected)

    assert second.subscribed == [("a", 0, None)]


async def test_publish_raises_while_resubscribing():
    unanswered = FakeConnection(subscribe_gate=asyncio.Event())
    harness = Harness(FakeBroker(unanswered))

    async with harness.client as client:
        await client.subscribe("a")
        await until(lambda: bool(unanswered.subscribed))
        with pytest.raises(aiomqtt.MqttError, match="Not connected"):
            await client.publish("b")


async def test_a_failed_resubscribe_reconnects():
    refused = FakeConnection(subscribe_error=aiomqtt.MqttError("Could not subscribe"))
    harness = Harness(FakeBroker(refused, FakeConnection()))

    async with harness.client as client:
        await client.subscribe("a")
        await until(lambda: client.connected)

    assert harness.sleeps == [1]


@pytest.mark.parametrize(
    ("topic", "resubscribed"),
    [
        (("a", NO_LOCAL), [("a", 0, NO_LOCAL)]),
        ([("a", 1), ("b", 2)], [("a", 1, None), ("b", 2, None)]),
        ([("a", NO_LOCAL)], [("a", 0, NO_LOCAL)]),
    ],
)
async def test_resubscribes_each_filter_of_a_subscribe(
    topic: SubscribeTopic,
    resubscribed: list[tuple[str, int, SubscribeOptions | None]],
):
    connection = FakeConnection()
    harness = Harness(FakeBroker(connection))

    async with harness.client as client:
        await client.subscribe(topic)
        await until(lambda: client.connected)

    assert connection.subscribed == resubscribed


async def test_unsubscribe_forgets_the_subscription():
    first, second = FakeConnection(), FakeConnection()
    harness = Harness(FakeBroker(first, second))

    async with harness.client as client:
        await client.subscribe([("a", 0), ("b", 0), ("c", 0)])
        await client.unsubscribe("a")
        await until(lambda: client.connected)
        await client.unsubscribe(["b"])
        first.drop()
        await until(lambda: bool(second.subscribed))

    assert first.subscribed == [("b", 0, None), ("c", 0, None)]
    assert first.unsubscribed == [["b"]]
    assert second.subscribed == [("c", 0, None)]


async def test_unsubscribe_while_resubscribing_waits_for_the_replay():
    gate = asyncio.Event()
    connection = FakeConnection(subscribe_gate=gate)
    harness = Harness(FakeBroker(connection))

    async with harness.client as client:
        await client.subscribe([("a", 0), ("b", 0)])
        await until(lambda: bool(connection.subscribed))
        unsubscribing = asyncio.ensure_future(client.unsubscribe("b"))
        await asyncio.sleep(0)
        assert not unsubscribing.done()
        gate.set()
        await unsubscribing

    assert connection.subscribed == [("a", 0, None), ("b", 0, None)]
    assert connection.unsubscribed == ["b"]


async def test_a_failed_subscribe_is_sent_on_the_next_connect():
    first, second = FakeConnection(), FakeConnection()
    harness = Harness(FakeBroker(first, second))

    async with harness.client as client:
        await until(lambda: client.connected)
        first.subscribe_error = LOST
        assert await client.subscribe("a") is None
        first.drop()
        await until(lambda: bool(second.subscribed))

    assert second.subscribed == [("a", 0, None)]


async def test_a_failed_unsubscribe_is_not_subscribed_again():
    first, second = FakeConnection(), FakeConnection()
    harness = Harness(FakeBroker(first, second))

    async with harness.client as client:
        await client.subscribe([("a", 0), ("b", 0)])
        await until(lambda: client.connected)
        first.unsubscribe_error = LOST
        await client.unsubscribe("a")
        first.drop()
        await until(lambda: bool(second.subscribed))

    assert second.subscribed == [("b", 0, None)]


async def test_messages_carry_on_across_reconnects():
    first, second = FakeConnection(), FakeConnection()
    harness = Harness(FakeBroker(first, second))

    async with harness.client as client:
        messages = client.messages
        first.deliver("a", b"1")
        first.drop()
        second.deliver("b", b"2")
        received = [await anext(messages), await anext(messages)]

    assert [(str(message.topic), message.payload) for message in received] == [
        ("a", b"1"),
        ("b", b"2"),
    ]


async def test_cancelling_a_wait_for_messages_leaves_the_client_running():
    connection = FakeConnection()
    harness = Harness(FakeBroker(connection))

    async with harness.client as client:
        waiter = asyncio.ensure_future(anext(client.messages))
        await until(lambda: client.connected)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        connection.deliver("a", b"1")
        message = await anext(client.messages)

    assert message.payload == b"1"


async def test_publish_raises_while_disconnected_and_is_not_sent_later():
    connection = FakeConnection()
    harness = Harness(FakeBroker(UNREACHABLE, connection))

    async with harness.client as client:
        with pytest.raises(aiomqtt.MqttError, match="Not connected to the MQTT broker"):
            await client.publish("a", b"lost")
        await until(lambda: client.connected)
        await client.publish("a", b"sent")

    assert connection.published == [("a", b"sent")]


async def test_a_publish_that_times_out_drops_the_connection():
    silent, back = FakeConnection(silent=True), FakeConnection()
    harness = Harness(FakeBroker(silent, back))

    async with harness.client as client:
        await until(lambda: client.connected)
        with pytest.raises(aiomqtt.MqttError, match="Operation timed out"):
            await client.publish("a", b"timed out", timeout=0.01)
        assert not client.connected
        with pytest.raises(aiomqtt.MqttError, match="Not connected to the MQTT broker"):
            await client.publish("a", b"dropped at once")
        await until(lambda: client.connected)
        await client.publish("a", b"sent")

    assert silent.exited
    assert back.published == [("a", b"sent")]


async def test_a_timeout_from_a_lost_connection_leaves_the_next_one_up():
    lost, back = FakeConnection(silent=True), FakeConnection()
    broker = FakeBroker(lost, back)
    harness = Harness(broker)

    async with harness.client as client:
        await until(lambda: client.connected)
        publishing = asyncio.ensure_future(client.publish("a", b"late", timeout=0.05))
        await asyncio.sleep(0)
        lost.drop()
        await until(lambda: len(broker.attempts) == 2 and client.connected)
        with pytest.raises(aiomqtt.MqttError, match="Operation timed out"):
            await publishing
        assert client.connected
        await client.publish("a", b"sent")

    assert back.published == [("a", b"sent")]


async def test_retries_with_backoff_capped_at_30_s():
    harness = Harness(FakeBroker(*[UNREACHABLE] * 7, FakeConnection()))

    async with harness.client as client:
        await until(lambda: client.connected)

    assert harness.sleeps == [1, 2, 4, 8, 16, 30, 30]


async def test_connection_resets_backoff():
    connection = FakeConnection()
    broker = FakeBroker(
        UNREACHABLE, UNREACHABLE, UNREACHABLE, connection, UNREACHABLE, FakeConnection()
    )
    harness = Harness(broker)

    async with harness.client as client:
        await until(lambda: client.connected)
        connection.drop()
        await until(lambda: not broker.outcomes and client.connected)

    assert harness.sleeps == [1, 2, 4, 1, 2]


async def test_backoff_never_exceeds_a_cap_below_one_second():
    harness = Harness(FakeBroker(UNREACHABLE, UNREACHABLE), backoff_cap=0.1)

    async with harness.client:
        await until(lambda: len(harness.sleeps) == 2)

    assert harness.sleeps == [0.1, 0.1]


@pytest.mark.parametrize("cap", [0, -1])
def test_rejects_a_backoff_cap_that_is_not_positive(cap: float):
    with pytest.raises(ValueError, match="backoff_cap must be positive"):
        Client("broker", backoff_cap=cap)


async def test_passes_its_arguments_to_aiomqtt_with_a_15_s_keepalive():
    broker = FakeBroker(FakeConnection())
    harness = Harness(broker, port=8883, username="user", transport="websockets")

    async with harness.client as client:
        await until(lambda: client.connected)

    assert broker.attempts == [
        (
            "broker",
            {
                "port": 8883,
                "username": "user",
                "password": None,
                "identifier": None,
                "keepalive": KEEPALIVE_SECONDS,
                "transport": "websockets",
            },
        )
    ]


async def test_logs_loss_and_reconnect_with_downtime():
    connection = FakeConnection()
    broker = FakeBroker(connection, UNREACHABLE, UNREACHABLE, FakeConnection())
    harness = Harness(broker)

    with capture_logs() as logs:
        async with harness.client as client:
            await until(lambda: client.connected)
            connection.drop()
            await until(lambda: not broker.outcomes and client.connected)

    assert [entry for entry in logs if entry["log_level"] != "debug"] == [
        {"event": "MQTT connected", "log_level": "info"},
        {
            "event": "MQTT connection lost, reconnecting",
            "log_level": "warning",
            "backoff_s": 1.0,
            "error": str(LOST),
        },
        {
            "event": "MQTT broker unavailable, retrying",
            "log_level": "warning",
            "backoff_s": 2.0,
            "error": str(UNREACHABLE),
        },
        {
            "event": "MQTT broker unavailable, retrying",
            "log_level": "warning",
            "backoff_s": 4.0,
            "error": str(UNREACHABLE),
        },
        {"event": "MQTT connected again", "log_level": "info", "down_s": 7.0},
    ]


async def test_exits_when_refusals_persist():
    harness = Harness(FakeBroker(*[NOT_AUTHORIZED] * 20))
    reason = (
        "MQTT broker still refuses the connection after 90 s: [code:135] Not authorized"
    )

    with capture_logs() as logs, pytest.raises(ProcessExitError, match="still refuses"):
        async with harness.client as client:
            await anext(client.messages)

    assert harness.exit_reasons == [reason]
    assert {
        "event": "MQTT broker still refuses the connection",
        "log_level": "error",
        "refusal_limit_s": 90,
        "exc_info": NOT_AUTHORIZED,
    } in logs
    assert harness.now >= 90


async def test_keeps_retrying_an_unreachable_broker():
    harness = Harness(FakeBroker(*[UNREACHABLE] * 100, FakeConnection()))

    async with harness.client as client:
        await until(lambda: client.connected)

    assert harness.exit_reasons == []
    assert harness.now > 2000


async def test_a_connection_restarts_the_refusal_count():
    dropped = FakeConnection()
    dropped.drop()
    broker = FakeBroker(
        *[NOT_AUTHORIZED] * 4, dropped, *[NOT_AUTHORIZED] * 3, FakeConnection()
    )
    harness = Harness(broker, refusal_limit=10)

    async with harness.client as client:
        await until(lambda: not broker.outcomes and client.connected)

    assert harness.exit_reasons == []


async def test_an_unreachable_broker_restarts_the_refusal_count():
    broker = FakeBroker(
        *[NOT_AUTHORIZED] * 4, UNREACHABLE, NOT_AUTHORIZED, FakeConnection()
    )
    harness = Harness(broker, refusal_limit=10)

    async with harness.client as client:
        await until(lambda: not broker.outcomes and client.connected)

    assert harness.exit_reasons == []


async def test_exit_disconnects_and_stops_reconnecting():
    connection = FakeConnection()
    broker = FakeBroker(connection)
    harness = Harness(broker)

    async with harness.client as client:
        await until(lambda: client.connected)

    assert connection.exited
    assert len(broker.attempts) == 1


async def test_exit_during_backoff_stops_reconnecting():
    broker = FakeBroker(UNREACHABLE)
    harness = Harness(broker)

    async with harness.client:
        await until(lambda: bool(harness.sleeps))

    assert len(broker.attempts) == 1


async def test_mqtt_error_while_disconnecting_on_exit_is_not_retried():
    connection = FakeConnection()
    connection.exit_error = LOST
    broker = FakeBroker(connection)
    harness = Harness(broker)

    async with harness.client as client:
        await until(lambda: client.connected)

    assert connection.exited
    assert len(broker.attempts) == 1


async def test_an_unexpected_error_surfaces_to_every_call():
    client = Harness(FakeBroker(RuntimeError("bug"))).client

    with pytest.raises(RuntimeError, match="bug"):
        async with client:
            await anext(client.messages)

    with pytest.raises(RuntimeError, match="bug"):
        await client.publish("a")
    with pytest.raises(RuntimeError, match="bug"):
        await client.subscribe("a")
    with pytest.raises(RuntimeError, match="bug"):
        await client.unsubscribe("a")


async def test_rejects_entering_an_active_client():
    harness = Harness(FakeBroker())

    async with harness.client as client:
        with pytest.raises(aiomqtt.MqttReentrantError, match="already active"):
            await client.__aenter__()


async def test_works_only_inside_async_with():
    harness = Harness(FakeBroker())

    with pytest.raises(aiomqtt.MqttError, match="only inside `async with`"):
        await harness.client.publish("a")
    async with harness.client:
        pass
    with pytest.raises(aiomqtt.MqttError, match="only inside `async with`"):
        await harness.client.subscribe("a")


@pytest.fixture
def exit_codes(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    codes: list[int] = []

    def fake_exit(code: int) -> NoReturn:
        codes.append(code)
        raise ProcessExitError

    monkeypatch.setattr(os, "_exit", fake_exit)
    return codes


def test_exit_with_reason_writes_termination_log(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, exit_codes: list[int]
):
    termination_log = tmp_path / "termination-log"
    monkeypatch.setattr("zero_aiomqtt.client._TERMINATION_LOG", termination_log)

    with pytest.raises(ProcessExitError):
        exit_with_reason("refused")

    assert termination_log.read_text() == "refused"
    assert exit_codes == [1]


def test_exit_with_reason_exits_without_termination_log(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, exit_codes: list[int]
):
    monkeypatch.setattr(
        "zero_aiomqtt.client._TERMINATION_LOG",
        tmp_path / "missing" / "termination-log",
    )

    with pytest.raises(ProcessExitError):
        exit_with_reason("refused")

    assert exit_codes == [1]
