"""``/health`` for the control pod's readiness probe (docs/adr/0001-dependency-outages.md)."""

import asyncio
from collections.abc import Callable

HEALTH_PORT = 8080
READ_TIMEOUT_SECONDS = 5

_NO_CONTENT = b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
_UNAVAILABLE = b"HTTP/1.1 503 Service Unavailable\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
_NOT_FOUND = b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"


async def start_health_server(
    is_ready: Callable[[], bool], port: int = HEALTH_PORT, host: str | None = None
) -> asyncio.Server:
    """Serve ``GET /health``: 204 while ``is_ready()``, else 503."""

    async def handle(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        try:
            async with asyncio.timeout(READ_TIMEOUT_SECONDS):
                request_line = await reader.readline()
                # Read the headers, so closing the socket doesn't reset the connection.
                while (await reader.readline()).strip():
                    pass
            match request_line.split()[:2]:
                case [b"GET", b"/health"]:
                    writer.write(_NO_CONTENT if is_ready() else _UNAVAILABLE)
                case _:
                    writer.write(_NOT_FOUND)
            await writer.drain()
        except TimeoutError:
            pass
        finally:
            writer.close()

    return await asyncio.start_server(handle, host=host, port=port)


async def serve_health(is_ready: Callable[[], bool]) -> None:
    """Serve ``/health`` on ``HEALTH_PORT`` until cancelled."""
    async with await start_health_server(is_ready) as server:
        await server.serve_forever()
