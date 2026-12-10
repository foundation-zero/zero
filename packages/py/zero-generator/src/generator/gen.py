"""Generators of random values of the basic types."""

import random
from collections.abc import Callable
from datetime import UTC, datetime
from functools import partial
from typing import Any, Literal, TypeVar, assert_never, cast

from .base import Generator

T = TypeVar("T")

type GeneratorType = Literal["bool", "int", "float", "str", "timestamp", "choice"]


def validate_type(type_name: str) -> GeneratorType:
    """Treat `type_name` as a generator type, without checking it."""
    return cast(GeneratorType, type_name)


class FnGenerator[T](Generator[T]):
    """Generates values by calling `fn`."""

    def __init__(self, fn: Callable[[], T]) -> None:
        self._fn = fn

    def gen(self, *args: object, **kwargs: object) -> T:
        """Return what `fn` returns for the given arguments."""
        return self._fn(*args, **kwargs)


def ensure_bounds(lt: float, gt: float) -> None:
    """Raise a `ValueError` unless the lower bound `lt` is below the upper bound `gt`."""
    if lt >= gt:
        raise ValueError(f"Lower bound must be less than upper bound: {lt} >= {gt}")


def int_(lt: int = 0, gt: int = 100) -> Generator[int]:
    """Generate integers from `lt` to `gt`, both included."""
    ensure_bounds(lt, gt)
    return FnGenerator(partial(random.randint, lt, gt))


def float_(lt: float = 0.0, gt: float = 100.0) -> Generator[float]:
    """Generate floats from `lt` to `gt`."""
    ensure_bounds(lt, gt)
    return FnGenerator(partial(random.uniform, lt, gt))


def str_(length: int = 10) -> Generator[str]:
    """Generate strings of `length` lowercase letters."""
    return FnGenerator(
        lambda: "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=length))
    )


def bool_() -> Generator[bool]:
    """Generate `True` or `False`."""
    return FnGenerator(partial(random.choice, [True, False]))


def choice[T](options: list[T]) -> Generator[T]:
    """Generate one of `options` each time."""
    return FnGenerator(partial(random.choice, options))


def timestamp() -> Generator[datetime]:
    """Generate the current time, in UTC."""
    return FnGenerator(lambda: datetime.now(tz=UTC))


def _lookup(generator_type: GeneratorType) -> Callable[..., Generator[object]]:
    match generator_type:
        case "bool":
            return bool_
        case "int":
            return int_
        case "float":
            return float_
        case "str":
            return str_
        case "timestamp":
            return timestamp
        case "choice":
            return choice
        case _:
            assert_never(generator_type)


def create_generator(
    generator_type: GeneratorType, *args: Any, **kwargs: Any
) -> Generator[object]:
    """Create a generator of `generator_type`, passing the arguments to its function, such as `int_`."""
    return _lookup(generator_type)(*args, **kwargs)
