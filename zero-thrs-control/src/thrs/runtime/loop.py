from asyncio import (
    Queue,
    TaskGroup,
    sleep,
)
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Protocol

import structlog

from thrs.runtime.messages import SimulationStatus
from thrs.runtime.runners.base import Runner, SnapshotRunner

if TYPE_CHECKING:
    from thrs.runtime.directives import DirectiveHandling


logger = structlog.stdlib.get_logger(__name__)


@dataclass(frozen=True)
class Request:
    status: SimulationStatus
    playback_rate: float
    pause_at: datetime | None


class Loop[R: Runner](Protocol):
    async def loop(self, runner: R) -> None: ...


class RealtimeLoop(Loop[Runner]):
    """Ticks a runner at realtime speed."""

    async def loop(self, runner: Runner) -> None:
        logger.debug("Loop started")

        sleep_duration = 1
        while True:
            async with TaskGroup() as tg:
                tg.create_task(sleep(sleep_duration))
                tg.create_task(runner.tick())


class ControllableLoop(Loop[SnapshotRunner]):
    """Ticks a runner as requested.

    It is paused (available), running at a playback rate, or stepping as fast
    as possible. While it ticks, the runner's latest tick and the status go out
    every publish interval of wall-clock time, and once more when it stops.

    Running and stepping stop at the first tick at or after pause_at, if that is later
    than the time when requested. An earlier pause_at sets no target, so a stale one is
    harmless: running then runs on, and stepping does nothing.
    """

    def __init__(
        self,
        tick_duration: timedelta,
        time_fn: Callable[[], datetime],
        directive_handling: DirectiveHandling,
        publish_interval: timedelta,
    ) -> None:
        self._requests = Queue[Request]()
        self._tick_duration = tick_duration
        self._publish_interval = publish_interval
        self._time_fn = time_fn
        self.requested = Request(status="available", playback_rate=1.0, pause_at=None)
        self._directive_handling = directive_handling
        directive_handling.register(self)

    async def loop(self, runner: SnapshotRunner) -> None:
        logger.debug("Loop started")

        while True:
            await self._send_status("available")
            self.requested = await self._requests.get()
            pause_at = self.requested.pause_at
            target = (
                pause_at
                if pause_at is not None and pause_at > self._time_fn()
                else None
            )

            match self.requested.status:
                case "running":
                    tick_interval = (
                        self._tick_duration.total_seconds()
                        / self.requested.playback_rate
                    )
                    await self._tick_until(runner, target, "running", tick_interval)
                case "stepping" if target is not None:
                    await self._tick_until(runner, target, "stepping", 0)
                case "stepping" | "available":
                    pass

    async def _tick_until(
        self,
        runner: SnapshotRunner,
        target: datetime | None,
        status: SimulationStatus,
        tick_interval: float,
    ) -> None:
        """Tick every `tick_interval` seconds until a request arrives or `target` is reached."""
        await self._send_status(status)
        async with TaskGroup() as publishing:
            publisher = publishing.create_task(
                self._publish_periodically(runner, status)
            )
            while self._requests.empty() and not self._reached(target):
                async with TaskGroup() as tg:
                    tg.create_task(sleep(tick_interval))
                    tg.create_task(runner.tick())
            publisher.cancel()
        await runner.publish()

    async def _publish_periodically(
        self, runner: SnapshotRunner, status: SimulationStatus
    ) -> None:
        while True:
            await sleep(self._publish_interval.total_seconds())
            await runner.publish()
            await self._send_status(status)

    def _reached(self, target: datetime | None) -> bool:
        return target is not None and self._time_fn() >= target

    async def _send_status(self, status: SimulationStatus) -> None:
        await self._directive_handling.send_status(self, status)

    def request(self, request: Request) -> None:
        logger.debug(
            "Loop request",
            status=request.status,
            playback_rate=request.playback_rate,
            pause_at=None if request.pause_at is None else request.pause_at.isoformat(),
        )
        self._requests.put_nowait(request)

    async def play(self) -> None:
        self.request(Request("running", 1.0, None))

    async def clear_previous(self) -> None:
        await self._directive_handling.clear_previous()
