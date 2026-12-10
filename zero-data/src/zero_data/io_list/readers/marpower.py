from collections.abc import Iterator
from pathlib import Path
from typing import Any

import polars as pl
from openpyxl import load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from zero_data.io_list.base import ReaderBase
from zero_data.io_list.types import IOResult, IOTopic, IOValue

_DATA_TYPES = {
    "Float": "REAL",
    "Double": "REAL",
    "Bool": "BOOLEAN",
    "UInt64": "BIGINT",
    "UInt32": "BIGINT",
    "UInt16": "INTEGER",
    "Int64": "BIGINT",
    "Int32": "INTEGER",
    "Int16": "INTEGER",
    "String": "STRING",
    "AsciiString": "STRING",
    "DateTime": "TIMESTAMP",
}

# Yard tags the workbook gets wrong, by Marpower tag: (as in the workbook, as on board).
# Each applies only while the workbook still holds the wrong tag.
_YARD_TAG_CORRECTIONS = {
    "COLDWATER_CAPTAINS_CABIN_FLOW": ("25001007_12", "25001037_12"),
    "COLDWATER_CREW_CABIN_PS_MID_FLOW": ("25001007_6", "25001037_6"),
    "COLDWATER_CREW_CABIN_SB_FWD_FLOW": ("25001007_4", "25001037_4"),
    "HOTWATER_CREW_CABIN_SB_AFT_FLOW": ("25001007_11", "25001037_11"),
    "HOTWATER_CREW_CABIN_SB_MID_FLOW": ("25001007_9", "25001037_9"),
    "GreyWaterFwd_Volume": ("34001025-03", "34001025-04"),
}


class MarpowerReader(ReaderBase):
    def __init__(self) -> None:
        self.topic_prefix = ""

    @staticmethod
    def _read_headers(workbook: Worksheet) -> Iterator[str]:
        """Determine the header starting from the first non-empty row of the Excel sheet."""
        last_main_header = None
        for col in workbook.columns:
            if col[0].value is None and col[1].value is None:
                break
            elif col[0].value is not None:
                last_main_header = col[0].value

            headers = [
                MarpowerReader.convert_value(header)
                for header in [last_main_header, col[1].value]
            ]
            yield " ".join(header for header in headers if header is not None)

    @staticmethod
    def _normalize_marpower_io_list(df: pl.DataFrame) -> pl.DataFrame:
        """Normalize the IO list by renaming columns and filtering out unnecessary rows."""
        renamed_df = df.rename(lambda c: c.replace(" ", "_").lower())
        filter_df = (
            renamed_df.filter(pl.col("deleted").is_null())
            .filter(pl.col("system") != "SPARE")
            .filter(pl.col("tag") != "SPARE")
        )
        missing_target_types = (
            filter_df.select(pl.col("target_type"))
            .unique()
            .filter(~pl.col("target_type").is_in(list(_DATA_TYPES.keys())))
            .to_series()
            .to_list()
        )
        if missing_target_types:
            raise ValueError(
                f"Missing target types in _DATA_TYPES mapping: {missing_target_types}"
            )
        yard_tag = pl.col("yard_tag").cast(pl.String)
        for tag, (wrong, right) in _YARD_TAG_CORRECTIONS.items():
            yard_tag = (
                pl.when((pl.col("tag") == tag) & (pl.col("yard_tag") == wrong))
                .then(pl.lit(right))
                .otherwise(yard_tag)
            )
        typed_df = (
            filter_df.with_columns(
                pl.col("target_type").replace_strict(_DATA_TYPES).alias("data_type"),
                yard_tag=yard_tag,
            )
        ).with_columns(tag=pl.col("tag").str.replace_all(r"-|\.", "_"))
        return typed_df.select(
            [
                "device",
                "tag",
                "yard_tag",
                "target_type",
                "terminal",
                "cabinet",
                "system",
                "description",
                "unit",
                "precision",
                "data_type",
                "mqtt_topic",
                "mqtt_json_path",
            ]
        ).cast(
            {
                "device": pl.String,
                "tag": pl.String,
                "yard_tag": pl.String,
                "target_type": pl.String,
                "terminal": pl.String,
                "cabinet": pl.String,
                "system": pl.String,
                "description": pl.String,
                "unit": pl.String,
                "precision": pl.String,
                "data_type": pl.String,
                "mqtt_topic": pl.String,
                "mqtt_json_path": pl.String,
            }
        )

    def _get_io_topics(self, df: pl.DataFrame) -> list[IOTopic]:
        """Get the IO topics from the DataFrame."""
        result = []
        for row in (
            df.drop_nulls("mqtt_topic")
            .group_by("mqtt_topic")
            .agg(pl.col("mqtt_json_path"), pl.col("data_type"), pl.col("yard_tag"))
            .iter_rows(named=True)
        ):
            topic = self.determine_topic(row)
            values = [
                IOValue.from_json_path(json_path=jp, data_type=dt, yard_tag=yt)
                for jp, dt, yt in zip(
                    row["mqtt_json_path"],
                    row["data_type"],
                    row["yard_tag"],
                    strict=False,
                )
            ]
            result.append(IOTopic(topic, values))
        return result

    def determine_topic(self, row: dict[str, Any]) -> str:
        """Create the topic out of a fixed prefix and a name that is a function of the IO list."""
        return (
            self.topic_prefix
            + row["mqtt_topic"].replace(" ", "-").replace("+", "").lower()
        )

    @classmethod
    def _read_bordered_column(cls, ws: Worksheet, col: int) -> Iterator[str | None]:
        """Read a column from the Excel sheet, returning only the values with borders."""
        last_val = None
        for cell in next(ws.iter_cols(col, col, 3)):
            if cell.border.top is not None and cell.border.top.style is not None:
                last_val = cls.convert_value(cell.value)
            yield last_val

    @classmethod
    def _read_marpower_excel(cls, path: Path) -> pl.DataFrame:
        """Read the AMCS Excel file and return a DataFrame."""
        workbook = load_workbook(path, data_only=True)
        headers = cls._read_headers(workbook["IO-List"])
        data = {
            header: cls._read_bordered_column(workbook["IO-List"], index + 1)
            for index, header in enumerate(headers)
        }
        return pl.DataFrame(data).filter(~pl.all_horizontal(pl.all().is_null()))

    def read_io_list(self, paths: list[Path]) -> IOResult:
        """Read the IO list from the given paths and return an IOResult."""
        io_lists = [
            self._normalize_marpower_io_list(self._read_marpower_excel(path))
            for path in paths
        ]
        io_list = pl.concat(io_lists)

        topics = self._get_io_topics(io_list)

        return IOResult(io_list, topics)
