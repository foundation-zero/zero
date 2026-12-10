import contextlib
import json
import logging
import signal
import sys
from pathlib import Path
from typing import Annotated, Any, Literal, assert_never, get_args

from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, CliApp, CliPositionalArg, CliSubCommand

from zero_data import atpx_asyncapi
from zero_data.asyncapi import build_asyncapi
from zero_data.config import io_lists
from zero_data.data_gen import DEFAULT_PUBLISH_INTERVAL_SECONDS, generate_data
from zero_data.device_metadata import generate_device_metadata
from zero_data.greptime.cli import GreptimeCmd
from zero_data.io_list import read_io_list
from zero_data.vector_gen import generate_vector


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        stream=sys.stdout,
    )


class GenerateDataCmd(BaseModel):
    """Generate values."""

    cache_dir: Annotated[
        str | None, Field(description="Directory to cache IO list results")
    ] = None

    exclude_io_lists: Annotated[
        list[str],
        Field(
            default_factory=list,
            description="IO list names to exclude (repeat option for multiple names)",
        ),
    ]

    interval: Annotated[
        float, Field(gt=0, description="Seconds between published values")
    ] = DEFAULT_PUBLISH_INTERVAL_SECONDS

    def cli_cmd(self) -> None:
        generate_data(
            excluded_io_list_names=self.exclude_io_lists,
            cache_dir=Path(self.cache_dir) if self.cache_dir else None,
            interval=self.interval,
        )


class GenerateVectorCmd(BaseModel):
    """Generate all vector resources."""

    cache_dir: Annotated[
        str | None, Field(description="Directory to cache IO list results")
    ] = None

    def cli_cmd(self) -> None:
        generate_vector(Path(self.cache_dir) if self.cache_dir else None)


SpecSource = Literal["marpower", "atpx"]


def build_spec(source: SpecSource, cache_dir: Path | None) -> dict[str, Any]:
    paths = [
        Path(f"io_lists/{file_name}")
        for io_source, file_names in io_lists
        if io_source == source
        for file_name in file_names
    ]
    io_result = read_io_list(paths, source, cache_dir)
    match source:
        case "marpower":
            return build_asyncapi(io_result)
        case "atpx":
            return atpx_asyncapi.build_asyncapi(
                io_result, atpx_asyncapi.read_fields(atpx_asyncapi.FIELDS_FILE)
            )
        case _:
            assert_never(source)


class GenerateAsyncapiCmd(BaseModel):
    """Generate the AsyncAPI documents of the MarPower topics and the A+T values."""

    spec_dir: Annotated[
        CliPositionalArg[str],
        Field(description="Directory to write each source's <source>.json into"),
    ]
    source: Annotated[
        list[SpecSource],
        Field(
            default_factory=lambda: list(get_args(SpecSource)),
            description="Sources to generate (repeat option for multiple sources)",
        ),
    ]
    cache_dir: Annotated[
        str | None, Field(description="Directory to cache IO list results")
    ] = None

    def cli_cmd(self) -> None:
        cache_dir = Path(self.cache_dir) if self.cache_dir else None
        for source in self.source:
            spec = build_spec(source, cache_dir)
            with (Path(self.spec_dir) / f"{source}.json").open("w") as spec_file:
                json.dump(spec, spec_file, indent=2)


class GenerateDeviceMetadataCmd(BaseModel):
    """Generate the dbt macro that loads marpower__device_metadata from its CSV."""

    def cli_cmd(self) -> None:
        generate_device_metadata()


class ZeroDataCli(BaseSettings, cli_kebab_case=True):
    """Zero Data.

    Zero Data is able to ingest various flavors of IO list (Marpower, Vitters)
    and combine it with a component list to output a description of the components
    of that system.

    Furthermore it is able to process those inputs into the RisingWave source and
    materialized views which can be synced to a dbt.
    """

    generate_data: CliSubCommand[GenerateDataCmd]
    generate_vector: CliSubCommand[GenerateVectorCmd]
    greptime: CliSubCommand[GreptimeCmd]
    generate_asyncapi: CliSubCommand[GenerateAsyncapiCmd]
    generate_device_metadata: CliSubCommand[GenerateDeviceMetadataCmd]

    def cli_cmd(self) -> None:
        CliApp.run_subcommand(self)


def run() -> None:
    setup_logging()
    # As PID 1, SIGTERM is ignored unless handled.
    signal.signal(signal.SIGTERM, lambda *_: signal.raise_signal(signal.SIGINT))
    with contextlib.suppress(KeyboardInterrupt):
        CliApp.run(ZeroDataCli)


if __name__ == "__main__":
    run()
