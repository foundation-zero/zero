from abc import ABC, abstractmethod
from decimal import Decimal
from math import isfinite
from pathlib import Path

from .types import IOResult


class ReaderBase(ABC):
    @abstractmethod
    def read_io_list(self, paths: list[Path]) -> IOResult: ...

    @staticmethod
    def convert_value(val: object) -> str | None:
        if val is None:
            return None
        elif isinstance(val, str):
            return val
        elif (
            isinstance(val, (int, float, Decimal)) and isfinite(val) and int(val) == val
        ):
            return str(int(val))
        else:
            return str(val)
