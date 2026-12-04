from functools import reduce
from typing import Any, Callable, ClassVar, Self, cast, get_type_hints

import generator.gen as gen
from annotated_types import Ge, Le
from generator import Generator, GeneratorConfig, create_generator
from generator.base import JSONGenerator
from pydantic import AliasGenerator, BaseModel, ConfigDict

from loads.sensors.units import ScalingMeta, VariableMeta

from ..util import camel_to_title, hyphenize, snake_to_title


class LoadsModel(BaseModel):
    """
    Pydantic model that supports generation of mock data
    and customization of the underlaying transport format of that mocked data.

    Suggestion: move both capabilities to zero-generator for better SOLID adherence.
    """

    model_config = ConfigDict(
        alias_generator=AliasGenerator(
            serialization_alias=hyphenize,
        ),
        extra="ignore",
    )

    TOPIC: ClassVar[str]

    @classmethod
    def make_generator(cls) -> Generator[str]:
        return JSONGenerator(
            {
                str(
                    field_info.validation_alias
                    if field_info.validation_alias
                    else field
                ): cls._create_generator(field_info.annotation, field_info.metadata)
                for field, field_info in cls.model_fields.items()
            },
        )

    @classmethod
    def gen_config(cls, interval: int = 10) -> GeneratorConfig:
        """Generate configuration for data generation."""
        return GeneratorConfig(
            topic=cls.TOPIC,
            interval=interval,
            generator=cls.make_generator(),
        )

    @classmethod
    def _create_generator(cls, base_type: Any, meta: list[Any]) -> Generator[object]:
        """Create a data generator based on the type and constraints."""

        minimum = cls.extract_minimum(meta)
        maximum = cls.extract_maximum(meta)

        if inverse_conversion := cls._extract_inverse_scaling_conversion(meta):
            type = gen.validate_type(
                cls._type_name(get_type_hints(inverse_conversion).get("return"))
            )
            lt = inverse_conversion(minimum) if minimum else 0
            gt = inverse_conversion(maximum) if maximum else 100
        else:
            type = gen.validate_type(cls._type_name(base_type))
            lt = minimum if minimum else 0
            gt = maximum if maximum else 100

        if type in ("int", "float"):
            return create_generator(type, lt=lt, gt=gt)
        else:
            return create_generator(type)

    @staticmethod
    def extract_minimum(meta: list[Any]) -> float | None:
        return next((cast(float, m.ge) for m in meta if isinstance(m, Ge)), None)

    @staticmethod
    def extract_maximum(meta: list[Any]) -> float | None:
        return next((cast(float, m.le) for m in meta if isinstance(m, Le)), None)

    @staticmethod
    def _extract_inverse_scaling_conversion(
        meta: list[Any],
    ) -> Callable[[float], int] | None:
        for m in meta:
            if isinstance(m, ScalingMeta):
                return m.inverse_conversion
        return None

    @staticmethod
    def extract_variable_meta(field: str, meta: list[Any]) -> VariableMeta | None:
        variable_metas = [m for m in meta if isinstance(m, VariableMeta)]
        base = VariableMeta(name=hyphenize(field))
        if variable_metas:
            return reduce(
                lambda a, b: a.override(b),
                [base, *variable_metas],
            )
        else:
            return base

    @classmethod
    def class_display_name(cls) -> str:
        return camel_to_title(cls.__name__)

    @classmethod
    def field_display_name(cls, name: str, meta: list[Any]) -> str:
        variable_meta = cls.extract_variable_meta(name, meta)
        return (
            variable_meta.display_name
            if variable_meta and variable_meta.display_name
            else f"{cls.class_display_name()} {snake_to_title(name)}"
        )

    @staticmethod
    def extract_scaling_conversion(meta: list[Any]) -> Callable[[int], float] | None:
        for m in meta:
            if isinstance(m, ScalingMeta):
                return m.conversion
        return None

    @staticmethod
    def _type_name(tp: Any) -> str:
        try:
            return tp.__name__
        except AttributeError:
            return str(tp)

    @classmethod
    def parse_message_payload(cls, payload: str | bytes) -> Self:
        return cls.model_validate_json(payload)
