import asyncio
import logging
import os
from typing import TYPE_CHECKING, NoReturn

import aiomqtt
import pytest
from aiomqtt.exceptions import MqttConnectError
from paho.mqtt.packettypes import PacketTypes
from paho.mqtt.reasoncodes import ReasonCode

from zero_aiomqtt import KEEPALIVE_SECONDS, Reconnector, exit_with_reason, new_client

if TYPE_CHECKING:
    from collections.abc import Callable, Coroutine
    from pathlib import Path

UNREACHABLE = aiomqtt.MqttError("[Errno 111] Connection refused")
NOT_AUTHORIZED = MqttConnectError(ReasonCode(PacketTypes.CONNACK, identifier=135))
LOST = aiomqtt.MqttError("Disconnected during message iteration")


class ProcessExitError(Exception):
    pass


class FakeTime:
    """A clock that only moves when the reconnector sleeps."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def clock(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class Harness:
    def __init__(self, *, refusal_limit: float = 90, backoff_cap: float = 30) -> None:
        self.time = FakeTime()
        self.exit_reasons: list[str] = []
        self.connected_during_pass: list[bool] = []
        self.reconnector = Reconnector(
            refusal_limit=refusal_limit,
            backoff_cap=backoff_cap,
            sleep=self.time.sleep,
            clock=self.time.clock,
            exit_process=self._exit,
        )

    def _exit(self, reason: str) -> NoReturn:
        self.exit_reasons.append(reason)
        raise ProcessExitError(reason)

    def session(
        self, *passes: Exception | None
    ) -> Callable[[], Coroutine[None, None, None]]:
        """A session whose n-th pass fails to connect with an error, or connects (None).

        A pass that connects then fails with ``LOST``, except the last, which returns.
        """
        remaining = list(passes)

        async def run_pass() -> None:
            outcome = remaining.pop(0)
            if outcome is not None:
                raise outcome
            self.reconnector.mark_connected()
            self.connected_during_pass.append(self.reconnector.connected)
            if remaining:
                raise LOST

        return run_pass


async def test_retries_with_backoff_capped_at_30_s():
    harness = Harness()

    await harness.reconnector.run(harness.session(*[UNREACHABLE] * 7, None))

    assert harness.time.sleeps == [1, 2, 4, 8, 16, 30, 30]


async def test_connection_resets_backoff():
    harness = Harness()

    await harness.reconnector.run(
        harness.session(UNREACHABLE, UNREACHABLE, UNREACHABLE, None, UNREACHABLE, None)
    )

    assert harness.time.sleeps == [1, 2, 4, 1, 2]


async def test_connected_only_between_mark_connected_and_failure():
    harness = Harness()
    assert not harness.reconnector.connected

    await harness.reconnector.run(harness.session(None, UNREACHABLE, None))

    assert harness.connected_during_pass == [True, True]
    assert not harness.reconnector.connected


async def test_logs_loss_and_reconnect_with_downtime(caplog: pytest.LogCaptureFixture):
    harness = Harness()

    with caplog.at_level(logging.INFO):
        await harness.reconnector.run(
            harness.session(None, UNREACHABLE, UNREACHABLE, None)
        )

    assert [(record.levelno, record.message) for record in caplog.records] == [
        (logging.INFO, "MQTT connected"),
        (
            logging.WARNING,
            "MQTT connection lost: Disconnected during message iteration; reconnecting in 1 s",
        ),
        (
            logging.WARNING,
            "MQTT broker unavailable: [Errno 111] Connection refused; retrying in 2 s",
        ),
        (
            logging.WARNING,
            "MQTT broker unavailable: [Errno 111] Connection refused; retrying in 4 s",
        ),
        (logging.INFO, "MQTT connected again after 7 s"),
    ]


async def test_exits_when_refusals_persist(caplog: pytest.LogCaptureFixture):
    harness = Harness()

    with pytest.raises(ProcessExitError):
        await harness.reconnector.run(harness.session(*[NOT_AUTHORIZED] * 20))

    reason = (
        "MQTT broker still refuses the connection after 90 s: [code:135] Not authorized"
    )
    assert harness.exit_reasons == [reason]
    assert (logging.ERROR, reason) in [
        (record.levelno, record.message) for record in caplog.records
    ]
    assert harness.time.now >= 90


async def test_keeps_retrying_an_unreachable_broker():
    harness = Harness()

    await harness.reconnector.run(harness.session(*[UNREACHABLE] * 100, None))

    assert harness.exit_reasons == []
    assert harness.time.now > 2000


async def test_connection_resets_refusal_timer():
    harness = Harness(refusal_limit=10)

    await harness.reconnector.run(
        harness.session(
            NOT_AUTHORIZED,
            NOT_AUTHORIZED,
            NOT_AUTHORIZED,
            None,
            NOT_AUTHORIZED,
            NOT_AUTHORIZED,
            None,
        )
    )

    assert harness.exit_reasons == []


async def test_unreachable_broker_resets_refusal_timer():
    harness = Harness(refusal_limit=10)

    await harness.reconnector.run(
        harness.session(
            NOT_AUTHORIZED,
            NOT_AUTHORIZED,
            NOT_AUTHORIZED,
            UNREACHABLE,
            NOT_AUTHORIZED,
            None,
        )
    )

    assert harness.exit_reasons == []


async def test_other_errors_propagate():
    harness = Harness()

    async def session() -> None:
        harness.reconnector.mark_connected()
        raise ValueError("bad payload")

    with pytest.raises(ValueError, match="bad payload"):
        await harness.reconnector.run(session)
    assert not harness.reconnector.connected


async def test_cancellation_propagates():
    reconnector = Reconnector()
    subscribed = asyncio.Event()

    async def session() -> None:
        reconnector.mark_connected()
        subscribed.set()
        await asyncio.Event().wait()

    task = asyncio.create_task(reconnector.run(session))
    await subscribed.wait()
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task
    assert not reconnector.connected


async def test_cancellation_during_backoff_propagates():
    reconnector = Reconnector()
    failed = asyncio.Event()

    async def session() -> None:
        failed.set()
        raise UNREACHABLE

    task = asyncio.create_task(reconnector.run(session))
    await failed.wait()
    await asyncio.sleep(0)
    task.cancel()

    with pytest.raises(asyncio.CancelledError):
        await task


async def test_mqtt_error_while_cancelling_ends_the_run():
    reconnector = Reconnector()
    subscribed = asyncio.Event()
    passes = 0

    async def session() -> None:
        nonlocal passes
        passes += 1
        reconnector.mark_connected()
        subscribed.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            raise LOST from None

    task = asyncio.create_task(reconnector.run(session))
    await subscribed.wait()
    task.cancel()

    with pytest.raises(aiomqtt.MqttError):
        await task
    assert passes == 1


async def test_new_client_defaults_keepalive_to_15_s():
    assert new_client("broker")._keepalive == KEEPALIVE_SECONDS


@pytest.mark.parametrize("option", ["clean_session", "clean_start"])
async def test_new_client_rejects_a_persistent_session(option: str):
    with pytest.raises(ValueError, match="persistent session"):
        new_client("broker", **{option: False})


@pytest.mark.parametrize("cap", [0, -1])
def test_rejects_a_backoff_cap_that_is_not_positive(cap: float):
    with pytest.raises(ValueError, match="backoff_cap must be positive"):
        Reconnector(backoff_cap=cap)


async def test_backoff_never_exceeds_a_cap_below_one_second():
    harness = Harness(backoff_cap=0.1)
    session = harness.session(UNREACHABLE, None, UNREACHABLE, None)

    await harness.reconnector.run(session)

    assert harness.time.sleeps == [0.1, 0.1, 0.1]


async def test_new_client_keepalive_can_be_overridden():
    assert new_client("broker", keepalive=30)._keepalive == 30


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
    monkeypatch.setattr("zero_aiomqtt.reconnector._TERMINATION_LOG", termination_log)

    with pytest.raises(ProcessExitError):
        exit_with_reason("refused")

    assert termination_log.read_text() == "refused"
    assert exit_codes == [1]


def test_exit_with_reason_exits_without_termination_log(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, exit_codes: list[int]
):
    monkeypatch.setattr(
        "zero_aiomqtt.reconnector._TERMINATION_LOG",
        tmp_path / "missing" / "termination-log",
    )

    with pytest.raises(ProcessExitError):
        exit_with_reason("refused")

    assert exit_codes == [1]
