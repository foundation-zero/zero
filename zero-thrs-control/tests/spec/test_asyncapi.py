from enum import Enum
from typing import Annotated, Any
from unittest.mock import Mock

import pytest
from asyncapi3.models import Channel, Operation, Server
from pydantic import AfterValidator, Field

from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.units import QUANTITY_KEYWORD, UnitMeta
from thrs.orchestration.config import Config
from thrs.runtime.descriptions.simulation import Mode, lookup_mode
from thrs.spec.asyncapi import (
    CHANNEL_TTL,
    _build_asyncapi,
    _channel_key,
    _message_key,
    _operation_key,
    generate_asyncapi,
)
from thrs.spec.recording_connector import TopicMapping

# ---------------------------------------------------------------------------
# Test Fixtures & Dummy Models
# ---------------------------------------------------------------------------


class NestedDetail(ThrsValues):
    code: int
    description: str


class SimplePayload(ThrsValues):
    status: str


class ComplexPayload(ThrsValues):
    reading: float
    detail: NestedDetail


@pytest.fixture
def sample_topics() -> list[TopicMapping]:
    return [
        TopicMapping(
            topic="actuators/valve",
            direction="send",
            payload_type=SimplePayload,
            component_type="valve",
        ),
        TopicMapping(
            topic="sensors/temperature",
            direction="receive",
            payload_type=ComplexPayload,
            component_type="temperature_sensor",
        ),
        TopicMapping(
            topic="sensors/pressure",
            direction="receive",
            payload_type=SimplePayload,  # Shared payload to test deduplication
            component_type="pressure_sensor",
        ),
    ]


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        ("sensors/temperature", "sensors_temperature"),
        ("a/b/c/d", "a_b_c_d"),
        ("status", "status"),
        ("/leading/and/trailing/", "_leading_and_trailing_"),
    ],
)
def test_channel_key_generation(topic: str, expected: str):
    assert _channel_key(topic) == expected


@pytest.mark.parametrize(
    ("topic", "expected"),
    [
        (
            Mock(topic="sensors/temperature"),
            "sensors_temperature",
        ),
        (Mock(topic="a/b/c/d"), "a_b_c_d"),
        (Mock(topic="status"), "status"),
        (
            Mock(topic="/leading/and/trailing/"),
            "_leading_and_trailing_",
        ),
    ],
)
def test_operation_key_generation(topic: Mock, expected: str):
    assert _operation_key(topic) == expected


def test_message_key_standard_class():
    assert _message_key(SimplePayload) == "SimplePayload"


def test_message_key_removes_brackets():
    class MockGeneric[T](ThrsValues):
        pass

    assert _message_key(MockGeneric[int]) == "MockGenericint"


def test_build_asyncapi_top_level_metadata():
    doc = _build_asyncapi("Custom Title", "2.0.0", Mode("thrs", {}, None), [])

    assert doc.asyncapi == "3.0.0"
    assert doc.info.title == "Custom Title"
    assert doc.info.version == "2.0.0"
    assert doc.default_content_type == "application/json"
    assert doc.servers
    assert "broker" in doc.servers.root
    assert isinstance(doc.servers.root["broker"], Server)
    assert doc.servers.root["broker"].protocol == "mqtt"
    assert doc.servers.root["broker"].protocol_version == "5.0"
    assert doc.servers.root["broker"].host == "localhost"


def test_build_asyncapi_channel_and_operation_mapping(
    sample_topics: list[TopicMapping],
):
    doc = _build_asyncapi(
        "THRS Control", "1.0.0", Mode("thrs", {}, None), sample_topics
    )

    for topic_data in sample_topics:
        channel_key = _channel_key(topic_data.topic)
        operation_key = _operation_key(topic_data)

        # Check Channel
        assert doc.channels
        assert channel_key in doc.channels.root
        channel = doc.channels.root[channel_key]
        assert isinstance(channel, Channel)
        assert channel.address == topic_data.topic

        extra = channel.model_extra or {}
        ttl = getattr(channel, "x-ttl", None) or extra.get("x-ttl")
        component_type = getattr(channel, "x-zero-component-type", None) or extra.get(
            "x-zero-component-type"
        )
        assert ttl == CHANNEL_TTL
        assert component_type == topic_data.component_type

        # Check Operation
        assert doc.operations
        assert operation_key in doc.operations.root
        operation = doc.operations.root[operation_key]
        assert isinstance(operation, Operation)
        assert operation.action == topic_data.direction
        assert operation.channel.ref == f"#/channels/{channel_key}"


def test_build_asyncapi_yard_tag_on_channel():
    topics = [
        TopicMapping("a/tagged", SimplePayload, "send", "pump", yard_tag="50001018"),
        TopicMapping("a/untagged", SimplePayload, "send", "pump"),
    ]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.channels
    channels = {
        key: channel.model_dump(by_alias=True, exclude_none=True)
        for key, channel in doc.channels.root.items()
    }
    assert channels["a_tagged"]["x-zero-yard-tag"] == "50001018"
    assert "x-zero-yard-tag" not in channels["a_untagged"]


def test_build_asyncapi_message_deduplication(sample_topics: list[TopicMapping]):
    doc = _build_asyncapi("THRS Control", "1.0.0", Mode("", {}, None), sample_topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.components
    assert doc.components.messages
    assert doc.components.schemas

    # SimplePayload is shared between actuators/valve and sensors/pressure
    expected_message_keys = {
        "SimplePayload",
        "ComplexPayload",
    }
    assert set(doc.components.messages.root.keys()) == expected_message_keys

    # ComplexPayload has NestedDetail in defs
    assert "NestedDetail" in doc.components.schemas.root


class Level(Enum):
    LOW = 1
    HIGH = 3


class LevelPayload(ThrsValues):
    level: Level


def test_build_asyncapi_names_enum_values():
    topics = [TopicMapping("pump/level", LevelPayload, "send", "pump")]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.components
    assert doc.components.schemas
    level = doc.components.schemas.root["Level"].model_dump(
        by_alias=True, exclude_none=True
    )
    assert level["type"] == "integer"
    assert level["oneOf"] == [
        {"const": 1, "title": "LOW"},
        {"const": 3, "title": "HIGH"},
    ]
    assert "enum" not in level


type _Fraction = Annotated[
    float,
    AfterValidator(lambda value: value),
    UnitMeta(modelica_name="ratio", quantity="ratio"),
]
type _BoundedFraction = Annotated[_Fraction, Field(ge=0.1, lt=1)]


class BoundedPayload(ThrsValues):
    fraction: _BoundedFraction


def test_build_asyncapi_writes_bounds_as_json_schema_keywords():
    topics = [TopicMapping("pump/fraction", BoundedPayload, "send", "pump")]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.components
    assert doc.components.schemas
    fraction = doc.components.schemas.root["_BoundedFraction"].model_dump(
        by_alias=True, exclude_none=True
    )
    assert fraction["minimum"] == 0.1
    assert fraction["exclusiveMaximum"] == 1
    assert "ge" not in fraction
    assert "lt" not in fraction


class StampedPayload(ThrsValues):
    setpoint: Stamped[float]


def test_build_asyncapi_stamped_values_may_leave_out_their_timestamp():
    topics = [TopicMapping("valve/set", StampedPayload, "receive", "valve")]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.components
    assert doc.components.schemas
    stamped = doc.components.schemas.root["Stamped_float_"].model_dump(
        by_alias=True, exclude_none=True
    )
    assert stamped["required"] == ["Value"]
    assert "TimeStamp" in stamped["properties"]


class Float32Payload(ThrsValues):
    setpoint: Stamped[float]
    optional: Stamped[float | None]
    tuning: Stamped[tuple[float, float, float]]
    on: Stamped[bool]


def test_build_asyncapi_stamped_numbers_are_float32():
    topics = [TopicMapping("valve/set", Float32Payload, "receive", "valve")]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.components
    assert doc.components.schemas
    schemas = doc.components.schemas.root

    def value(name: str) -> dict[str, Any]:
        return schemas[name].model_dump(by_alias=True, exclude_none=True)["properties"][
            "Value"
        ]

    assert value("Stamped_float_")["format"] == "float"
    assert value("Stamped_Union_float__NoneType__")["anyOf"][0]["format"] == "float"
    # Tuples are controller state, which no client writes.
    assert all(
        "format" not in item
        for item in value("Stamped_tuple_float__float__float__")["prefixItems"]
    )
    assert "format" not in value("Stamped_bool_")


def test_build_asyncapi_topics_are_sorted():
    topics = [
        TopicMapping("z/topic", SimplePayload, "receive", "valve"),
        TopicMapping("a/topic", SimplePayload, "receive", "valve"),
        TopicMapping("m/topic", SimplePayload, "receive", "valve"),
    ]
    doc = _build_asyncapi("THRS", "1.0", Mode("", {}, None), topics)  # pyrefly: ignore[bad-argument-type]

    assert doc.channels
    channel_keys = list(doc.channels.root.keys())
    assert channel_keys == ["a_topic", "m_topic", "z_topic"]


def _resolved(
    schemas: dict[str, dict[str, Any]], schema: dict[str, Any]
) -> dict[str, Any]:
    reference = schema.get("$ref")
    if reference is None:
        return schema
    return _resolved(schemas, schemas[reference.split("/")[-1]])


def test_every_numeric_parameter_states_its_quantity(settings: Config):
    mode = lookup_mode("thrs")
    doc = generate_asyncapi(settings, mode)

    assert doc.components
    assert doc.components.schemas
    schemas = {
        name: schema.model_dump(by_alias=True, exclude_none=True)
        for name, schema in doc.components.schemas.root.items()
    }
    parameters = [
        (f"{module}.{name}", _resolved(schemas, schema))
        for module, description in mode.control_modules.items()
        for name, schema in schemas[description.parameters_cls.__name__][
            "properties"
        ].items()
    ]
    # zero-ui shows a boolean as a switch and an array as a PID tuning.
    without_quantity = [
        parameter
        for parameter, schema in parameters
        if schema.get("type") not in ("boolean", "array")
        and QUANTITY_KEYWORD not in schema
    ]

    assert parameters
    assert without_quantity == []
