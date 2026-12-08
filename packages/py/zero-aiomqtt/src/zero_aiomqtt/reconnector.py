"""Reconnect loop for aiomqtt 2.x apps (docs/adr/0001-dependency-outages.md).

TODO: delete this package once aiomqtt 3, with ``reconnect=True``,
is stable.
"""

import asyncio
import logging
import os
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, NoReturn

import aiomqtt
from aiomqtt.exceptions import MqttConnectError

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

logger = logging.getLogger(__name__)

KEEPALIVE_SECONDS = 15

_FIRST_BACKOFF_SECONDS = 1.0
_TERMINATION_LOG = Path("/dev/termination-log")


def new_client(hostname: str, **kwargs: Any) -> aiomqtt.Client:
    """Build an ``aiomqtt.Client`` with a 15 s keepalive unless ``kwargs`` sets one.

    Call it inside the session, so every pass gets a new client and nothing
    queued during an outage is sent afterwards.
    """
    if kwargs.get("clean_session") is False or kwargs.get("clean_start") is False:
        msg = "A persistent session would deliver messages queued during an outage"
        raise ValueError(msg)
    kwargs.setdefault("keepalive", KEEPALIVE_SECONDS)
    return aiomqtt.Client(hostname, **kwargs)


def exit_with_reason(reason: str) -> NoReturn:
    """Exit at once with ``reason`` as the container's termination message.

    ``os._exit`` because the session may run next to an HTTP server or other
    tasks, where a ``SystemExit`` would wait on them or be swallowed.
    """
    try:
        _TERMINATION_LOG.write_text(reason)
    except OSError:
        logger.debug("No %s to write to (not in Kubernetes?)", _TERMINATION_LOG)
    logging.shutdown()
    os._exit(1)


class Reconnector:
    """Runs an MQTT session again and again until it returns.

    The session opens its clients with ``new_client``, subscribes, calls
    ``mark_connected`` and then handles messages. When it raises an
    ``aiomqtt.MqttError`` the reconnector waits with exponential backoff up to
    ``backoff_cap`` seconds and runs it again; a connection resets the backoff.
    A broker that keeps refusing the connection (CONNACK refused) for
    ``refusal_limit`` seconds ends the process; one that is unreachable is
    retried for as long as it takes.
    """

    def __init__(
        self,
        *,
        backoff_cap: float = 30,
        refusal_limit: float = 90,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
        exit_process: Callable[[str], NoReturn] = exit_with_reason,
    ) -> None:
        if backoff_cap <= 0:
            msg = f"backoff_cap must be positive, not {backoff_cap}"
            raise ValueError(msg)
        self._backoff_cap = backoff_cap
        self._refusal_limit = refusal_limit
        self._sleep = sleep
        self._clock = clock
        self._exit_process = exit_process
        self._connected = False
        self._backoff = min(_FIRST_BACKOFF_SECONDS, self._backoff_cap)
        self._down_since: float | None = None
        self._refused_since: float | None = None

    @property
    def connected(self) -> bool:
        """Whether the current session has connected and not failed since."""
        return self._connected

    def mark_connected(self) -> None:
        """Mark the session connected, once its clients are entered and subscribed."""
        self._connected = True
        self._backoff = min(_FIRST_BACKOFF_SECONDS, self._backoff_cap)
        self._refused_since = None
        if self._down_since is None:
            logger.info("MQTT connected")
        else:
            down = self._clock() - self._down_since
            logger.info(f"MQTT connected again after {down:.0f} s")
            self._down_since = None

    async def run(self, session: Callable[[], Awaitable[None]]) -> None:
        """Run ``session`` until it returns, reconnecting on ``aiomqtt.MqttError``."""
        while True:
            try:
                await session()
            except aiomqtt.MqttError as error:
                # Cancelled while the client disconnected: aiomqtt raised its
                # own error in place of the CancelledError.
                task = asyncio.current_task()
                if task is not None and task.cancelling():
                    raise
                self._retry_after(error)
            else:
                return
            finally:
                self._connected = False
            await self._sleep(self._backoff)
            self._backoff = min(self._backoff * 2, self._backoff_cap)

    def _retry_after(self, error: aiomqtt.MqttError) -> None:
        now = self._clock()
        if self._connected:
            logger.warning(
                f"MQTT connection lost: {error}; reconnecting in {self._backoff:.0f} s"
            )
        else:
            logger.warning(
                f"MQTT broker unavailable: {error}; retrying in {self._backoff:.0f} s"
            )
        if self._down_since is None:
            self._down_since = now

        if not isinstance(error, MqttConnectError):
            self._refused_since = None
            return
        if self._refused_since is None:
            self._refused_since = now
        if now - self._refused_since >= self._refusal_limit:
            reason = f"MQTT broker still refuses the connection after {self._refusal_limit:.0f} s: {error}"
            logger.error(reason)
            self._exit_process(reason)
