import asyncio

from domestic_control.health import start_health_server


async def _get(port: int, path: str) -> bytes:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    writer.write(f"GET {path} HTTP/1.1\r\nHost: localhost\r\n\r\n".encode())
    await writer.drain()
    status_line = await reader.readline()
    writer.close()
    await writer.wait_closed()
    return status_line


async def test_health_follows_readiness():
    ready = False
    server = await start_health_server(lambda: ready, port=0, host="127.0.0.1")
    port = server.sockets[0].getsockname()[1]
    async with server:
        assert await _get(port, "/health") == b"HTTP/1.1 503 Service Unavailable\r\n"
        ready = True
        assert await _get(port, "/health") == b"HTTP/1.1 204 No Content\r\n"
        assert await _get(port, "/other") == b"HTTP/1.1 404 Not Found\r\n"
