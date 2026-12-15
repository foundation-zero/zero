"""Readiness over HTTP: `GET /health` answers 204 while MQTT is connected, else 503."""

import asyncio
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager, suppress

HEALTH_PORT = 8080
READ_TIMEOUT_SECONDS = 5

_CONNECTED = b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
_NOT_CONNECTED = b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
_NOT_FOUND = b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"


@asynccontextmanager
async def serve_health(
    connected: Callable[[], bool], port: int = HEALTH_PORT
) -> AsyncGenerator[asyncio.Server]:
    """Serve `/health` from `connected` while the block runs."""

    async def respond(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        # TimeoutError is an OSError
        with suppress(OSError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            async with asyncio.timeout(READ_TIMEOUT_SECONDS):
                request = await reader.readuntil(b"\r\n\r\n")
            if request.split(b" ")[1:2] != [b"/health"]:
                writer.write(_NOT_FOUND)
            else:
                writer.write(_CONNECTED if connected() else _NOT_CONNECTED)
            await writer.drain()
        writer.close()

    server = await asyncio.start_server(respond, port=port)
    async with server:
        yield server
