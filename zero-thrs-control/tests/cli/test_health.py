import asyncio
from socket import AF_INET

import pytest

from thrs.cli import health
from thrs.cli.health import serve_health


async def get(port: int, path: str) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(f"GET {path} HTTP/1.1\r\nHost: localhost\r\n\r\n".encode())
    await writer.drain()
    status_line = await reader.readline()
    writer.close()
    await writer.wait_closed()
    return status_line


@pytest.mark.parametrize(
    ("connected", "status_line"),
    [
        (True, b"HTTP/1.1 204 No Content\r\n"),
        (False, b"HTTP/1.1 503 Service Unavailable\r\n"),
    ],
)
async def test_health_answers_whether_mqtt_is_connected(
    connected: bool, status_line: bytes
):
    async with serve_health(lambda: connected, port=0) as server:
        # Each address family gets its own free port
        port = next(
            socket.getsockname()[1]
            for socket in server.sockets
            if socket.family == AF_INET
        )

        assert await get(port, "/health") == status_line
        assert await get(port, "/other") == b"HTTP/1.1 404 Not Found\r\n"


async def test_health_closes_a_silent_connection(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(health, "READ_TIMEOUT_SECONDS", 0.01)
    async with serve_health(lambda: True, port=0) as server:
        port = next(
            socket.getsockname()[1]
            for socket in server.sockets
            if socket.family == AF_INET
        )
        reader, writer = await asyncio.open_connection("127.0.0.1", port)

        assert await reader.read() == b""
        writer.close()
        await writer.wait_closed()
