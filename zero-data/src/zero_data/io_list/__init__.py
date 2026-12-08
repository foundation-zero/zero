from pathlib import Path

from .base import ReaderBase
from .readers.cached import CachedReader
from .types import IOResult, Source


def read_io_list(
    paths: list[Path],
    source: Source,
    cache_dir: Path | None = None,
) -> IOResult:
    def cache(reader: ReaderBase) -> CachedReader | ReaderBase:
        return reader if cache_dir is None else CachedReader(reader, cache_dir)

    # A reader loads its parsing libraries (openpyxl, numpy) only when it's used,
    # so every zero-data command doesn't pay for them at startup.
    if source == "marpower":
        from .readers.marpower import MarpowerReader  # noqa: PLC0415

        return cache(MarpowerReader()).read_io_list(paths)
    if source == "sail_system":
        from .readers.sail_system import SailSystemReader  # noqa: PLC0415

        return cache(SailSystemReader()).read_io_list(paths)
    if source == "atpx":
        from .readers.atpx import AtpxReader  # noqa: PLC0415

        return cache(AtpxReader()).read_io_list(paths)
    raise ValueError(f"Unsupported IOSource type: {source}")
