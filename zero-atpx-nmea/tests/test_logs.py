import asyncio
import logging
from unittest.mock import ANY

import pytest
import structlog

from zero_atpx_nmea.mqtt import RecoveringBroker, RecoveringClient

client_log = logging.getLogger("zmqtt.client")


async def test_client_lines_name_the_broker_without_tracebacks(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
):
    run_loops: list[asyncio.Task[None]] = []
    broker_names: list[object] = []

    async def run_loop() -> None:
        broker_names.append(structlog.contextvars.get_contextvars().get("broker_name"))
        client_log.warning("Connection lost, reconnecting...")

    async def connect(_: RecoveringClient) -> None:
        broker_names.append(structlog.contextvars.get_contextvars().get("broker_name"))
        refused = ConnectionRefusedError(111, "Connect call failed")
        client_log.warning(
            "Connection failed, retrying in %.1fs", 2.0, exc_info=refused
        )
        run_loops.append(asyncio.create_task(run_loop()))

    monkeypatch.setattr(RecoveringClient, "connect", connect)
    await RecoveringBroker("broker:1883", name="atpx-mqtt").connect()
    await run_loops[0]

    assert broker_names == ["atpx-mqtt", "atpx-mqtt"]
    assert "broker_name" not in structlog.contextvars.get_contextvars()
    failed, lost = caplog.records
    assert (failed.getMessage(), failed.exc_info) == (
        "Connection failed, retrying in 2.0s",
        None,
    )
    assert failed.__dict__["error"] == (
        "ConnectionRefusedError: [Errno 111] Connect call failed"
    )
    assert lost.getMessage() == "Connection lost, reconnecting..."


def test_errors_keep_their_traceback(caplog: pytest.LogCaptureFixture):
    client_log.error("Failed", exc_info=RuntimeError("boom"))

    [record] = caplog.records
    assert (record.message, record.exc_info) == ("Failed", (RuntimeError, ANY, None))
    assert not hasattr(record, "error")
