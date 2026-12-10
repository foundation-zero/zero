"""The generator protocol, and what to publish where."""

import json
from dataclasses import dataclass
from typing import Protocol, TypeVar

T = TypeVar("T")


class Generator[T](Protocol):
    """Produces a new value on each call of `gen`."""

    def gen(self) -> T:
        """Return the next value."""
        ...


class JSONGenerator(Generator[str]):
    """Generates JSON text for an object, each field from its own generator."""

    def __init__(self, values: dict[str, Generator[object]]) -> None:
        self.values = values

    def gen(self) -> str:
        """Return the object as a JSON string, with a new value for each field."""
        return json.dumps(
            {field: generator.gen() for field, generator in self.values.items()}
        )


@dataclass
class GeneratorConfig:
    """Publish the generator's values on `topic`, every `interval` seconds."""

    topic: str
    interval: int
    generator: Generator[str]
