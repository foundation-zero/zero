from typing import Annotated, Any, ClassVar

from aiomqtt import Topic, Wildcard
from pydantic import BaseModel, ValidationInfo, model_validator
from sqlmodel import Field, SQLModel


class TopicMessageMixin:
    TOPIC: ClassVar[str]
    id: str

    @classmethod
    def wildcard(cls) -> Wildcard:
        return Wildcard(cls.TOPIC.replace(":id", "#"))

    @classmethod
    def extract_id(cls, topic: Topic) -> str | None:
        if ":id" in cls.TOPIC:
            without_id = cls.TOPIC.replace(":id", "", count=1)
            return topic.value.replace(without_id, "", count=1)
        return None

    @model_validator(mode="before")
    @classmethod
    def _id_from_context(cls, values: Any, info: ValidationInfo) -> Any:
        if "id" not in values and isinstance(info.context, dict):
            values["id"] = info.context.get("id")
        return values


class Message(TopicMessageMixin, BaseModel):
    TOPIC: ClassVar[str]
    id: str


class Model(TopicMessageMixin, SQLModel):
    __table_args__ = {"schema": "domestic"}

    TOPIC: ClassVar[str]
    id: str


class AirConditioning(Model, table=True):
    __tablename__ = "air_conditioning"
    TOPIC: ClassVar[str] = "domestic/ac"
    id: Annotated[str, Field(primary_key=True)]
    actual_temperature: float | None
    temperature_setpoint: float | None
    actual_humidity: float | None
    humidity_setpoint: float | None


class Amplifier(Model, table=True):
    __tablename__ = "amplifiers"

    TOPIC: ClassVar[str] = "domestic/amplifiers"
    id: Annotated[str, Field(primary_key=True)]
    on: bool


class Blind(Model, table=True):
    __tablename__ = "blinds"
    TOPIC: ClassVar[str] = "domestic/blinds"
    id: Annotated[str, Field(primary_key=True)]
    room_id: str
    level: Annotated[float, Field(ge=0, le=1)]


class LightingGroup(Model, table=True):
    __tablename__ = "lighting_groups"
    TOPIC: ClassVar[str] = "domestic/lighting-groups"
    id: Annotated[str, Field(primary_key=True)]
    room_id: str
    level: Annotated[float, Field(ge=0, le=1)]


class Ventilation(Model, table=True):
    __tablename__ = "ventilation"
    TOPIC: ClassVar[str] = "domestic/ventilation"
    id: Annotated[str, Field(primary_key=True)]
    actual_co2: float | None
    co2_setpoint: float | None


class RoomTemperatureSetpoint(Message):
    TOPIC: ClassVar[str] = "domestic/control/room-temperature-setpoint/:id"
    temperature: float


class RoomHumiditySetpoint(Message):
    TOPIC: ClassVar[str] = "domestic/control/room-humidity-setpoint/:id"
    humidity: float


class RoomCo2Setpoint(Message):
    TOPIC: ClassVar[str] = "domestic/control/room-co2-setpoint/:id"
    co2: float
