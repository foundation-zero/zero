import json
from dataclasses import dataclass
from typing import Protocol, TypeVar

T = TypeVar("T")


class Generator[T](Protocol):
    def gen(self) -> T: ...


class JSONGenerator(Generator[str]):
    """
    Wrapper around other Generator instances that expose Generator interface itself.
    Produces JSON values
    """

    def __init__(self, values: dict[str, Generator[object]]) -> None:
        self.values = values

    def gen(self) -> str:
        return json.dumps(
            {field: generator.gen() for field, generator in self.values.items()}
        )


@dataclass
class GeneratorConfig:
    topic: str
    interval: int
    generator: Generator[str]
