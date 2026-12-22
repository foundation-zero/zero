from typing import Protocol


class Runner(Protocol):
    async def tick(self) -> None: ...


class SnapshotRunner(Runner, Protocol):
    """A runner that keeps its latest tick in memory until `publish` sends it."""

    async def publish(self) -> None: ...
