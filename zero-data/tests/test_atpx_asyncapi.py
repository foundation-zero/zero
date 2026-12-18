from contextlib import AbstractContextManager, nullcontext
from pathlib import Path

import polars as pl
import pytest
from structlog.testing import capture_logs

from zero_data.atpx_asyncapi import (
    FIELDS_FILE,
    SUBSCRIBE_CHANNEL,
    build_asyncapi,
    check_fields,
    read_fields,
)
from zero_data.config import io_lists
from zero_data.io_list import read_io_list
from zero_data.io_list.types import IOResult


@pytest.fixture(scope="module")
def io_result() -> IOResult:
    paths = [
        Path(f"io_lists/{file_name}")
        for source, file_names in io_lists
        if source == "atpx"
        for file_name in file_names
    ]
    return read_io_list(paths, "atpx")


def a_t_fields(*fields: tuple[int, str]) -> IOResult:
    return IOResult(
        io_list=pl.DataFrame(
            {
                "id": [field_id for field_id, _ in fields],
                "key": [key for _, key in fields],
            }
        ),
        topics=[],
    )


def test_listed_fields_are_a_t_fields(io_result: IOResult):
    check_fields(io_result, read_fields(FIELDS_FILE))


def test_channels_are_the_listed_fields(io_result: IOResult):
    fields = read_fields(FIELDS_FILE)

    spec = build_asyncapi(io_result, fields)

    assert spec["channels"].keys() - {SUBSCRIBE_CHANNEL} == set(fields)
    assert spec["operations"].keys() == spec["channels"].keys()


def test_channel_address_is_the_processor_topic():
    spec = build_asyncapi(a_t_fields((5376, "heading_degt")), ["heading_degt"])

    assert spec["channels"]["heading_degt"]["address"] == (
        "atpx/processed/heading_degt/atprocessor_0"
    )
    assert spec["channels"][SUBSCRIBE_CHANNEL]["address"] == (
        "atpx/processed/+/atprocessor_0"
    )


@pytest.mark.parametrize(
    ("fields", "expectation"),
    [
        (["heading_degt"], nullcontext()),
        (
            ["heading_degt", "bearing"],
            pytest.raises(ValueError, match="Not in the A\\+T field list: bearing"),
        ),
        (
            ["heading_degt", "heading_degt"],
            pytest.raises(ValueError, match="Listed more than once: heading_degt"),
        ),
    ],
)
def test_check_fields(fields: list[str], expectation: AbstractContextManager[object]):
    with expectation:
        check_fields(a_t_fields((5376, "heading_degt")), fields)


def test_check_fields_warns_on_a_shared_name():
    with capture_logs() as logs:
        check_fields(
            a_t_fields((1280, "heading_degt"), (5376, "heading_degt")), ["heading_degt"]
        )

    assert logs == [
        {
            "event": "Field ids share a name; its channel carries whichever of them the sender sends",
            "log_level": "warning",
            "field_ids": [1280, 5376],
            "field": "heading_degt",
            "sender": "atprocessor_0",
        }
    ]
