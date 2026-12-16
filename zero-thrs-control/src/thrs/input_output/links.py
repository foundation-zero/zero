"""Links: lambdas that read one field of a values model, and the paths they read.

A Link such as `lambda values: values.drives_temperature_supply.temperature` is
checked by pyrefly against its model, and `link_path` gives the path it reads,
`"drives_temperature_supply.temperature"`, by calling it on a stand-in that
records the attributes read. The stand-in takes any name: pyrefly is what
catches a misspelled field.

A target that picks a Parameter by the Control mode, such as `lambda
parameters, mode: parameters.a if mode.is_warmup else parameters.b`, gives
the paths of every Parameter it can pick through `link_candidates`.
"""

from collections.abc import Callable
from typing import cast

from thrs.input_output.base import Stamped

type Link[Values, T] = Callable[[Values], Stamped[T]]
"""Reads one stamped field of `Values`, such as a sensor's temperature."""

type ParameterLink[Parameters, T] = Callable[[Parameters], T]
"""Reads one Parameter."""

type MeasurementLink[Values] = Callable[
    [Values], Stamped[float] | Stamped[float | None]
]
"""Reads one measurement of `Values`, which may be missing."""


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


class _Mode:
    """A stand-in Control mode answering each yes/no question asked about it.

    A question is an attribute read as yes or no, such as `mode.is_warmup`.
    It gives `answers` in turn, then yes, and keeps every answer it gave.
    """

    __slots__ = ("_answers", "given")

    def __init__(self, answers: list[bool]) -> None:
        self._answers = answers
        self.given: list[bool] = []

    def __getattr__(self, name: str) -> bool:
        if name.startswith("__"):
            raise AttributeError(name)
        asked = len(self.given)
        given = self._answers[asked] if asked < len(self._answers) else True
        self.given.append(given)
        return given


def link_candidates[Parameters, Mode](
    target: Callable[[Parameters, Mode], object],
) -> list[str]:
    """The paths of the Parameters `target` picks from.

    It calls `target` once per way through the questions it asks about the
    mode, and lists the paths in the order it reaches them answering yes first.
    """
    paths: list[str] = []

    def explore(answers: list[bool]) -> None:
        mode = _Mode(answers)

        def answered(parameters: Parameters) -> object:
            return target(parameters, cast(Mode, mode))

        path = link_path(answered)
        if path not in paths:
            paths.append(path)
        for asked in range(len(answers), len(mode.given)):
            explore([*mode.given[:asked], False])

    explore([])
    return paths
