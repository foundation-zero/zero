"""Links: lambdas that read one field of a values model, and the paths they read.

A Link such as `lambda values: values.drives_temperature_supply.temperature` is
checked by pyrefly against its model, and `link_path` gives the path it reads,
`"drives_temperature_supply.temperature"`, by calling it on a stand-in that
records the attributes read. The stand-in takes any name: pyrefly is what
catches a misspelled field.
"""

from collections.abc import Callable
from typing import cast

from thrs.input_output.base import Stamped

type Link[Values, T] = Callable[[Values], Stamped[T]]
"""Reads one stamped field of `Values`, such as a sensor's temperature."""


class _Recorder:
    __slots__ = ("_path",)

    def __init__(self, path: tuple[str, ...]) -> None:
        self._path = path

    def __getattr__(self, name: str) -> _Recorder:
        if name.startswith("__"):
            raise AttributeError(name)
        return _Recorder((*self._path, name))


def link_path[Values](link: Callable[[Values], object]) -> str:
    """The path of the field that `link` reads, such as `"a.b"`."""
    recorded = link(cast(Values, _Recorder(())))
    if not isinstance(recorded, _Recorder):
        raise TypeError(f"Not a field: {recorded!r}")
    return ".".join(recorded._path)
