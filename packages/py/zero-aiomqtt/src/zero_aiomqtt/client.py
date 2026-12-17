"""Reconnecting stand-in for ``aiomqtt.Client`` 2.x (docs/adr/0001-dependency-outages.md).

TODO: delete this package once aiomqtt 3, with ``Client(reconnect=True)``,
is stable.
"""

import asyncio
import contextlib
import logging
import math
import os
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple, NoReturn, Self

import aiomqtt
import structlog
from aiomqtt.exceptions import MqttConnectError
from paho.mqtt.subscribeoptions import SubscribeOptions

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Awaitable, Callable
    from types import TracebackType

    from aiomqtt.types import PayloadType, SubscribeTopic
    from paho.mqtt.properties import Properties
    from paho.mqtt.reasoncodes import ReasonCode

logger = structlog.stdlib.get_logger(__name__)

KEEPALIVE_SECONDS = 15

_FIRST_BACKOFF_SECONDS = 1.0
_TERMINATION_LOG = Path("/dev/termination-log")


def exit_with_reason(reason: str) -> NoReturn:
    """Exit at once with ``reason`` as the container's termination message.

    ``os._exit`` because the client runs next to an HTTP server or other
    tasks, where a ``SystemExit`` would wait on them or be swallowed.
    """
    try:
        _TERMINATION_LOG.write_text(reason)
    except OSError:
        logger.debug(
            "No termination log to write to (not in Kubernetes?)",
            file=str(_TERMINATION_LOG),
        )
    logging.shutdown()
    os._exit(1)


class _Subscription(NamedTuple):
    qos: int
    options: SubscribeOptions | None
    properties: Properties | None


class Client:
    """``aiomqtt.Client`` that stays connected: it reconnects after every ``MqttError``.

    ``async with`` returns at once and connects in the background, retrying
    with exponential backoff up to ``backoff_cap`` seconds. Subscriptions are
    remembered and sent again on every connect; ``messages`` carries on across
    reconnects. ``subscribe`` and ``unsubscribe`` return ``None`` when they
    cannot reach the broker. ``publish`` raises ``aiomqtt.MqttError`` while
    disconnected, and a publish that times out drops the connection, so a broker
    that stopped answering fails the next publishes at once instead of each
    after its timeout.
    A broker that keeps refusing the connection (CONNACK refused) for
    ``refusal_limit`` seconds ends the process; one that is unreachable is
    retried for as long as it takes. Other arguments go to ``aiomqtt.Client``.
    """

    def __init__(  # noqa: PLR0913 (aiomqtt's own arguments)
        self,
        hostname: str,
        port: int = 1883,
        *,
        username: str | None = None,
        password: str | None = None,
        identifier: str | None = None,
        keepalive: int = KEEPALIVE_SECONDS,
        backoff_cap: float = 30,
        refusal_limit: float = 90,
        new_client: Callable[..., aiomqtt.Client] = aiomqtt.Client,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
        clock: Callable[[], float] = time.monotonic,
        exit_process: Callable[[str], NoReturn] = exit_with_reason,
        **kwargs: Any,
    ) -> None:
        if backoff_cap <= 0:
            raise ValueError(f"backoff_cap must be positive, not {backoff_cap}")
        self._hostname = hostname
        self._client_kwargs: dict[str, Any] = {
            "port": port,
            "username": username,
            "password": password,
            "identifier": identifier,
            "keepalive": keepalive,
            **kwargs,
        }
        self._backoff_cap = backoff_cap
        self._refusal_limit = refusal_limit
        self._new_client = new_client
        self._sleep = sleep
        self._clock = clock
        self._exit_process = exit_process
        self._subscriptions: dict[str, _Subscription] = {}
        # Held while the subscriptions change or are sent, so the broker ends
        # up subscribed to exactly the remembered ones.
        self._subscriptions_lock = asyncio.Lock()
        self._messages: asyncio.Queue[aiomqtt.Message] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None
        self._client: aiomqtt.Client | None = None
        self._connected = False
        self._unresponsive = asyncio.Event()
        self._backoff = min(_FIRST_BACKOFF_SECONDS, self._backoff_cap)
        self._down_since: float | None = None
        self._refused_since: float | None = None

    @property
    def connected(self) -> bool:
        """Whether the client is connected and has sent its subscriptions."""
        return self._connected and not self._unresponsive.is_set()

    @property
    def messages(self) -> AsyncIterator[aiomqtt.Message]:
        """Messages from every connection, in the order they arrived."""
        return self._iterate_messages()

    async def __aenter__(self) -> Self:
        """Start connecting in the background and return without waiting for it."""
        if self._task is not None and not self._task.done():
            raise aiomqtt.MqttReentrantError("The client is already active")
        self._task = asyncio.create_task(self._keep_connected())
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Disconnect and stop reconnecting."""
        task = self._running_task()
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    async def subscribe(
        self,
        /,
        topic: SubscribeTopic,
        qos: int = 0,
        options: SubscribeOptions | None = None,
        properties: Properties | None = None,
        *,
        timeout: float | None = None,  # noqa: ASYNC109 (aiomqtt's signature)
    ) -> tuple[int, ...] | list[ReasonCode] | None:
        """Subscribe now if connected and again on every connect.

        Returns the broker's answer, or ``None`` when it cannot be reached.
        """
        self._running_task()
        async with self._subscriptions_lock:
            self._subscriptions |= {
                name: _Subscription(topic_qos, topic_options, properties)
                for name, (topic_qos, topic_options) in _topic_filters(
                    topic, qos, options
                ).items()
            }
            if self._client is None:
                return None
            try:
                return await self._client.subscribe(
                    topic, qos, options, properties, timeout=timeout
                )
            except aiomqtt.MqttError as error:
                logger.debug("Subscribing on the next connect", error=str(error))
                return None

    async def unsubscribe(
        self,
        /,
        topic: str | list[str],
        properties: Properties | None = None,
        *,
        timeout: float | None = None,  # noqa: ASYNC109 (aiomqtt's signature)
    ) -> None:
        """Forget the subscription, and unsubscribe if connected."""
        self._running_task()
        async with self._subscriptions_lock:
            for name in [topic] if isinstance(topic, str) else topic:
                self._subscriptions.pop(name, None)
            if self._client is None:
                return
            try:
                await self._client.unsubscribe(topic, properties, timeout=timeout)
            except aiomqtt.MqttError as error:
                logger.debug(
                    "Not subscribed again on the next connect", error=str(error)
                )

    async def publish(  # noqa: PLR0913 (aiomqtt's own arguments)
        self,
        /,
        topic: str,
        payload: PayloadType = None,
        qos: int = 0,
        retain: bool = False,  # noqa: FBT001, FBT002 (aiomqtt's signature)
        properties: Properties | None = None,
        *,
        timeout: float | None = None,  # noqa: ASYNC109 (aiomqtt's signature)
    ) -> None:
        """Publish, or raise ``aiomqtt.MqttError`` while disconnected.

        A publish that times out raises and drops the connection to reconnect.
        """
        self._running_task()
        client = self._client
        if client is None or not self.connected:
            raise aiomqtt.MqttError("Not connected to the MQTT broker")
        try:
            # aiomqtt reports its own timeout as a plain MqttError: time out here to tell it apart.
            async with asyncio.timeout(client.timeout if timeout is None else timeout):
                await client.publish(
                    topic, payload, qos, retain, properties, timeout=math.inf
                )
        except TimeoutError:
            # Not when the connection it went out on was replaced in the meantime
            if self._client is client:
                self._unresponsive.set()
            raise aiomqtt.MqttError("Operation timed out") from None

    def _running_task(self) -> asyncio.Task[None]:
        """The background task, or raise why there is none running."""
        if self._task is None or self._task.cancelled():
            raise aiomqtt.MqttError("The client works only inside `async with`")
        if self._task.done():
            # The reconnect loop only ends by raising: surface its error.
            self._task.result()
        return self._task

    async def _iterate_messages(self) -> AsyncIterator[aiomqtt.Message]:
        while True:
            task = self._running_task()
            message = asyncio.ensure_future(self._messages.get())
            try:
                await asyncio.wait([message, task], return_when=asyncio.FIRST_COMPLETED)
            except asyncio.CancelledError:
                message.cancel()
                raise
            if message.done():
                yield message.result()
            else:
                # The background task stopped: the next `_running_task` says why.
                message.cancel()

    async def _keep_connected(self) -> None:
        while True:
            try:
                await self._connect_once()
            except aiomqtt.MqttError as error:
                # Cancelled while the client disconnected: aiomqtt raised its
                # own error in place of the CancelledError.
                task = asyncio.current_task()
                if task is not None and task.cancelling():
                    raise asyncio.CancelledError from error
                self._retry_after(error)
            finally:
                self._client = None
                self._connected = False
                self._unresponsive.clear()
            await self._sleep(self._backoff)
            self._backoff = min(self._backoff * 2, self._backoff_cap)

    async def _connect_once(self) -> None:
        async with self._new_client(self._hostname, **self._client_kwargs) as client:
            # From here on `subscribe` sends directly, so none falls between
            # the replay and the connection.
            self._client = client
            # Read messages while resubscribing: aiomqtt notices a dropped
            # connection only in `messages`, so a `subscribe` would wait out
            # its timeout and asyncio would log the unread disconnect error.
            forwarding = asyncio.ensure_future(self._forward(client.messages))
            subscribing = asyncio.ensure_future(self._resubscribe(client))
            unresponsive = asyncio.ensure_future(self._unresponsive.wait())
            try:
                await asyncio.wait(
                    [subscribing, forwarding], return_when=asyncio.FIRST_COMPLETED
                )
                if not subscribing.done():
                    forwarding.result()  # It ends only by raising: the drop.
                subscribing.result()
                self._mark_connected()
                await asyncio.wait(
                    [forwarding, unresponsive], return_when=asyncio.FIRST_COMPLETED
                )
                if not forwarding.done():
                    raise aiomqtt.MqttError("A publish timed out")
                await forwarding
            finally:
                for task in (subscribing, forwarding, unresponsive):
                    task.cancel()
                await asyncio.gather(
                    subscribing, forwarding, unresponsive, return_exceptions=True
                )

    async def _resubscribe(self, client: aiomqtt.Client) -> None:
        async with self._subscriptions_lock:
            for name, subscription in self._subscriptions.items():
                await client.subscribe(name, *subscription)

    async def _forward(self, messages: AsyncIterator[aiomqtt.Message]) -> None:
        async for message in messages:
            self._messages.put_nowait(message)

    def _mark_connected(self) -> None:
        self._connected = True
        self._backoff = min(_FIRST_BACKOFF_SECONDS, self._backoff_cap)
        self._refused_since = None
        if self._down_since is None:
            logger.info("MQTT connected")
        else:
            down = self._clock() - self._down_since
            logger.info("MQTT connected again", down_s=down)
            self._down_since = None

    def _retry_after(self, error: aiomqtt.MqttError) -> None:
        now = self._clock()
        if self._connected:
            logger.warning(
                "MQTT connection lost, reconnecting",
                backoff_s=self._backoff,
                error=str(error),
            )
        else:
            logger.warning(
                "MQTT broker unavailable, retrying",
                backoff_s=self._backoff,
                error=str(error),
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
            logger.error(
                "MQTT broker still refuses the connection",
                refusal_limit_s=self._refusal_limit,
                exc_info=error,
            )
            self._exit_process(reason)


def _topic_filters(
    topic: SubscribeTopic, qos: int, options: SubscribeOptions | None
) -> dict[str, tuple[int, SubscribeOptions | None]]:
    """The QoS and options of each filter in ``subscribe``'s ``topic`` forms."""
    match topic:
        case str():
            return {topic: (qos, options)}
        case (str() as name, SubscribeOptions() as topic_options):
            return {name: (qos, topic_options)}
        case _:
            return {
                name: (setting, None) if isinstance(setting, int) else (qos, setting)
                for name, setting in topic
            }
