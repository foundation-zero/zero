import random
from datetime import UTC, datetime
from typing import Annotated, Any, override

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter
from pydantic.alias_generators import to_pascal

from zero_data.data_gen import Generator
from zero_data.io_list.enums import field_enum
from zero_data.io_list.managed_topics import ComponentType, ManagedTopic, extract_parts
from zero_data.io_list.types import IOTopic, IOValue


class MarpowerStruct[T](BaseModel):
    model_config = ConfigDict(populate_by_name=True, alias_generator=to_pascal)
    value: T
    timestamp: Annotated[datetime, Field(alias="TimeStamp")]
    is_valid: bool = True
    has_value: bool = True


class MarpowerGenerator(Generator):
    @override
    def get_topic(self, topic: IOTopic) -> str:
        return topic.topic

    @override
    def serialize_message(self, message: dict[str, Any]) -> bytes:
        return TypeAdapter(dict[str, dict[str, Any]]).dump_json(message, by_alias=True)

    @override
    def generate_message(self, topic: IOTopic) -> dict[str, Any]:
        parts = extract_parts(topic)
        component = parts.component if isinstance(parts, ManagedTopic) else None
        return {
            field.name: self.generate_random_value(field, component)
            for field in topic.fields
        }

    def generate_random_value(
        self, field: IOValue, component: ComponentType | None = None
    ) -> Any:
        if component and (enum := field_enum(component, field.name)):
            message = self._generate_marpower_struct(random.choice(list(enum)).value)
        else:
            message = self._random_message(field.data_type)
        return message.model_dump(by_alias=True)

    def _random_message(
        self, data_type: str
    ) -> (
        MarpowerStruct[bool]
        | MarpowerStruct[float]
        | MarpowerStruct[int]
        | MarpowerStruct[datetime]
        | MarpowerStruct[str]
    ):
        """Generate a random value based on the data type."""
        match data_type:
            case "BOOLEAN":
                return self._generate_marpower_struct(
                    random.choice([True, False]),
                )
            case "REAL":
                return self._generate_marpower_struct(
                    random.normalvariate(mu=10, sigma=1.0)
                )
            case "BIGINT":
                return self._generate_marpower_struct(random.randint(0, 100))
            case "INTEGER":
                return self._generate_marpower_struct(
                    random.binomialvariate(n=10, p=0.5)
                )
            case "TIMESTAMP":
                return self._generate_marpower_struct(datetime.now(tz=UTC))
            case "STRING":
                return self._generate_marpower_struct(
                    "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=10))
                )
            case _:
                raise KeyError(f"Unknown type: {data_type}")

    def _generate_marpower_struct[T](self, value: T) -> MarpowerStruct[T]:
        return MarpowerStruct(
            value=value,
            timestamp=datetime.now(tz=UTC),
            is_valid=True,
            has_value=True,
        )
