from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from typing import override
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest

from thrs.runtime.directives import DirectiveHandling
from thrs.runtime.loop import (
    ControllableLoop,
    Loop,
    RealtimeLoop,
    Request,
)
from thrs.runtime.messages import SimulationStatus
from thrs.runtime.runners.base import Runner

START = datetime(2026, 11, 13, 10, tzinfo=UTC)
PAUSE = Request("available", 1.0, None)
# A publish interval no test outlasts
NEVER = timedelta(hours=1)


class Clock:
    """A simulation clock that each tick of the runner advances."""

    def __init__(self, tick_duration: timedelta):
        self.tick_duration = tick_duration
        self.time = START

    def __call__(self) -> datetime:
        return self.time


def make_runner(clock: Clock, block_after_first_call: bool = False):
    started = asyncio.Event()
    release = asyncio.Event()
    calls = Mock()

    async def tick() -> None:
        calls()
        clock.time += clock.tick_duration
        started.set()

        if block_after_first_call:
            await release.wait()

    runner = MagicMock()
    runner.tick = AsyncMock(side_effect=tick)
    runner.publish = AsyncMock()
    runner.calls = calls
    runner.started = started
    runner.release = release
    return runner


class RecordingHooks(DirectiveHandling):
    # A fake: DirectiveHandling's own __init__ needs directive channels.
    def __init__(self) -> None:  # pyrefly: ignore[missing-super-call]
        self.calls: list[str] = []
        self._recorded = asyncio.Condition()

    @override
    def register(self, loop: ControllableLoop) -> None:
        pass

    @override
    async def send_status(self, loop: ControllableLoop, status: SimulationStatus):
        self.calls.append(status)
        async with self._recorded:
            self._recorded.notify_all()

    async def wait_until(self, predicate: Callable[[list[str]], bool]) -> None:
        async with self._recorded:
            await asyncio.wait_for(
                self._recorded.wait_for(lambda: predicate(self.calls)), timeout=1
            )

    async def wait_until_available(self, times: int) -> None:
        await self.wait_until(lambda calls: calls.count("available") >= times)


@asynccontextmanager
async def looping[R: Runner](loop: Loop[R], runner: R) -> AsyncGenerator[None]:
    loop_task = asyncio.create_task(loop.loop(runner))
    try:
        yield
    finally:
        loop_task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await loop_task


async def test_loop_steps_to_pause_at():
    clock = Clock(timedelta(seconds=2))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock)

    async with looping(loop, runner):
        loop.request(Request("stepping", 1.0, START + timedelta(seconds=5)))
        await hooks.wait_until_available(2)

    # The first tick at or after pause_at: 2 s, 4 s, 6 s.
    assert runner.calls.call_count == 3
    assert clock.time == START + timedelta(seconds=6)
    assert hooks.calls == ["available", "stepping", "available"]


async def test_loop_stepping_without_a_later_pause_at_does_nothing():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock)

    async with looping(loop, runner):
        loop.request(Request("stepping", 1.0, START))
        await hooks.wait_until_available(2)

    assert runner.calls.call_count == 0
    assert hooks.calls == ["available", "available"]


async def test_loop_runs_until_pause_at():
    clock = Clock(timedelta(milliseconds=100))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock)

    async with looping(loop, runner):
        loop.request(Request("running", 10, START + timedelta(milliseconds=300)))
        await hooks.wait_until_available(2)

    assert runner.calls.call_count == 3
    assert hooks.calls == ["available", "running", "available"]


async def test_loop_runs_on_with_a_past_pause_at():
    clock = Clock(timedelta(milliseconds=100))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock)
    third_tick = asyncio.Event()
    runner.calls.side_effect = lambda: (
        third_tick.set() if runner.calls.call_count == 3 else None
    )

    async with looping(loop, runner):
        loop.request(Request("running", 10, START))
        await asyncio.wait_for(third_tick.wait(), timeout=1)
        loop.request(PAUSE)
        await hooks.wait_until_available(2)

    assert runner.calls.call_count >= 3


async def test_loop_publishes_and_reports_every_publish_interval_while_running():
    clock = Clock(timedelta(milliseconds=100))
    hooks = RecordingHooks()
    loop = ControllableLoop(
        clock.tick_duration, clock, hooks, timedelta(milliseconds=20)
    )
    runner = make_runner(clock)

    async with looping(loop, runner):
        loop.request(Request("running", 100, None))
        await hooks.wait_until(lambda calls: calls.count("running") == 3)

        assert runner.publish.await_count == 2
        assert hooks.calls == ["available", "running", "running", "running"]


async def test_loop_publishes_and_reports_every_publish_interval_while_stepping():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(
        clock.tick_duration, clock, hooks, timedelta(milliseconds=20)
    )
    runner = make_runner(clock)

    async with looping(loop, runner):
        loop.request(Request("stepping", 1.0, START + timedelta(days=365)))
        await hooks.wait_until(lambda calls: calls.count("stepping") == 3)

        assert runner.publish.await_count == 2


async def test_loop_publishes_the_last_tick_before_it_reports_available():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock)
    statuses_at_publish = list[list[str]]()
    runner.publish.side_effect = lambda: statuses_at_publish.append(list(hooks.calls))

    async with looping(loop, runner):
        loop.request(Request("stepping", 1.0, START + timedelta(seconds=2)))
        await hooks.wait_until_available(2)

    assert statuses_at_publish == [["available", "stepping"]]


async def test_loop_publishes_nothing_while_paused():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(
        clock.tick_duration, clock, hooks, timedelta(milliseconds=10)
    )
    runner = make_runner(clock)

    async with looping(loop, runner):
        await hooks.wait_until_available(1)
        await asyncio.sleep(0.05)

    assert runner.publish.await_count == 0
    assert hooks.calls == ["available"]


async def test_loop_pause_interrupts_stepping():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock, block_after_first_call=True)

    async with looping(loop, runner):
        loop.request(Request("stepping", 1.0, START + timedelta(hours=1)))
        await asyncio.wait_for(runner.started.wait(), timeout=1)

        loop.request(PAUSE)
        runner.release.set()
        await hooks.wait_until_available(2)

    assert runner.calls.call_count == 1
    assert hooks.calls[:3] == ["available", "stepping", "available"]


async def test_loop_keeps_the_last_request():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock, block_after_first_call=True)
    request = Request("running", 2.0, START + timedelta(minutes=1))

    async with looping(loop, runner):
        loop.request(request)
        await asyncio.wait_for(runner.started.wait(), timeout=1)

        assert loop.requested == request


async def test_loop_play_runs_until_pause():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock, block_after_first_call=True)

    async with looping(loop, runner):
        loop.request(Request("running", 2.0, None))

        await asyncio.wait_for(runner.started.wait(), timeout=1)
        assert runner.calls.call_count == 1
        assert hooks.calls == ["available", "running"]

        loop.request(PAUSE)
        runner.release.set()
        await hooks.wait_until_available(2)

    assert runner.calls.call_count == 1
    assert hooks.calls[:3] == ["available", "running", "available"]


async def test_loop_play_runs_at_the_normal_rate():
    clock = Clock(timedelta(seconds=1))
    hooks = RecordingHooks()
    loop = ControllableLoop(clock.tick_duration, clock, hooks, NEVER)
    runner = make_runner(clock, block_after_first_call=True)

    async with looping(loop, runner):
        await loop.play()
        await asyncio.wait_for(runner.started.wait(), timeout=1)
        runner.release.set()

    assert runner.calls.call_count == 1
    assert loop.requested == Request("running", 1.0, None)
    assert hooks.calls[:2] == ["available", "running"]


async def test_loop_clear_previous_clears_the_directive_handling():
    directive_handling = Mock(DirectiveHandling)
    loop = ControllableLoop(
        timedelta(seconds=1), Clock(timedelta(seconds=1)), directive_handling, NEVER
    )

    await loop.clear_previous()

    assert directive_handling.clear_previous.await_count == 1


async def test_realtime_loop_ticks_the_runner():
    clock = Clock(timedelta(seconds=1))
    loop = RealtimeLoop()
    runner = make_runner(clock)

    async with looping(loop, runner):
        await asyncio.wait_for(runner.started.wait(), timeout=1)

    assert runner.calls.call_count == 1
