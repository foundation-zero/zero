from pathlib import Path

from .base import ReaderBase
from .readers.cached import CachedReader
from .types import IOResult, Source

# A reader loads its parsing libraries (openpyxl, numpy) only when it's used,
# so every zero-data command doesn't pay for them at startup.
lazy from .readers.atpx import AtpxReader
lazy from .readers.marpower import MarpowerReader
lazy from .readers.sail_system import SailSystemReader


def read_io_list(
    paths: list[Path],
    source: Source,
    cache_dir: Path | None = None,
) -> IOResult:
    def cache(reader: ReaderBase) -> CachedReader | ReaderBase:
        return reader if cache_dir is None else CachedReader(reader, cache_dir)

    if source == "marpower":
        return cache(MarpowerReader()).read_io_list(paths)
    if source == "sail_system":
        return cache(SailSystemReader()).read_io_list(paths)
    if source == "atpx":
        return cache(AtpxReader()).read_io_list(paths)
    raise ValueError(f"Unsupported IOSource type: {source}")
