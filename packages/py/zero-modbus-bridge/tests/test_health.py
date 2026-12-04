import asyncio
import contextlib
import socket
from unittest.mock import AsyncMock, MagicMock

import pytest
import uvicorn
from faststream.asgi import HttpHandler, make_ping_asgi
from faststream.asgi.types import Message, Scope
from faststream.mqtt import ReconnectConfig

from zero_modbus_bridge import health
from zero_modbus_bridge.health import live, make_health_asgi, run_with_health
from zero_modbus_bridge.mqtt import RecoveringBroker


async def _probe(handler: HttpHandler) -> int:
    """GET the handler like the kubelet does and return the status code."""
    sent = []

    async def send(message: Message) -> None:
        sent.append(message)

    scope: Scope = {"type": "http", "method": "GET", "path": "/health", "headers": []}
    await handler(scope, AsyncMock(), send)
    status = sent[0]["status"]
    assert isinstance(status, int)
    return status


def _broker(*, answers: bool) -> MagicMock:
    return MagicMock(ping=AsyncMock(return_value=answers))


def _bridge(*, reading: bool) -> MagicMock:
    return MagicMock(has_read_recently=MagicMock(return_value=reading))


@pytest.mark.parametrize(
    ("answers", "reading", "status"),
    [(True, True, 204), (False, True, 500), (True, False, 500)],
)
async def test_ready_while_broker_answers_and_gateway_reads(
    answers: bool, reading: bool, status: int
):
    broker = _broker(answers=answers)
    handler = make_health_asgi(broker, _bridge(reading=reading))

    assert await _probe(handler) == status


async def test_pings_with_a_timeout_below_the_probe_timeout():
    broker = _broker(answers=True)

    await _probe(make_health_asgi(broker, _bridge(reading=True)))

    broker.ping.assert_awaited_once_with(4.0)


async def test_live_without_checking_the_broker():
    assert await _probe(live) == 204


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


async def _status(port: int, path: str) -> int:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(
        f"GET {path} HTTP/1.1\r\nHost: test\r\nConnection: close\r\n\r\n".encode()
    )
    status_line = await reader.readline()
    writer.close()
    return int(status_line.split()[1])


async def test_serves_both_probes_while_the_broker_is_unreachable(
    monkeypatch: pytest.MonkeyPatch,
):
    port = _free_port()
    monkeypatch.setattr(health, "HEALTH_PORT", port)
    broker = RecoveringBroker(
        f"127.0.0.1:{_free_port()}", reconnect=ReconnectConfig(max_attempts=None)
    )

    async def after_startup() -> None:
        raise AssertionError("ran without a broker")

    # Stop uvicorn the way a SIGTERM does, so it closes its socket; cancelling its
    # task would leave the socket open. FastStream's own exit() doesn't reach it.
    uvicorn_servers: list[uvicorn.Server] = []

    class RecordedServer(uvicorn.Server):
        def __init__(self, config: uvicorn.Config) -> None:
            super().__init__(config)
            uvicorn_servers.append(self)

    monkeypatch.setattr(uvicorn, "Server", RecordedServer)

    server = asyncio.create_task(
        run_with_health(broker, after_startup, make_ping_asgi(broker, timeout=1.0))
    )
    try:
        for _ in range(50):
            try:
                assert await _status(port, "/health") == 500
                assert await _status(port, "/live") == 204
                break
            except ConnectionRefusedError:
                await asyncio.sleep(0.1)
        else:
            pytest.fail("/health never came up")
    finally:
        for uvicorn_server in uvicorn_servers:
            uvicorn_server.should_exit = True
        # If uvicorn never started or doesn't stop, cancel it, so the test reports
        # its own failure rather than a timeout.
        _, still_running = await asyncio.wait({server}, timeout=5)
        for task in still_running:
            task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await server
