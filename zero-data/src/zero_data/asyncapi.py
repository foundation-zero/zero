"""The AsyncAPI 3.0 document of the MarPower (AMCS) topics, built from the IO list."""

import logging
import re
from collections import defaultdict
from enum import IntEnum
from typing import Any

import stringcase

from zero_data.device_metadata import read_devices
from zero_data.io_list.enums import field_enum
from zero_data.io_list.extra_topics import EXTRA_TOPICS
from zero_data.io_list.managed_topics import (
    SYSTEMS,
    ManagedTopic,
    extract_managed_topics,
)
from zero_data.io_list.types import IOResult, IOTopic

logger = logging.getLogger(__name__)

# The IO list names every topic under this segment; the document keeps it as
# an address parameter, filled in from the environment variable of the same
# name as THRS does (production: marpower, simulation: simulation).
TOPIC_ROOT = "marpower"
ENV_KEY = "x-env"

CHANNEL_TTL = "1h"

JSON_TYPES = {
    "REAL": "number",
    "BOOLEAN": "boolean",
    "INTEGER": "integer",
    "BIGINT": "integer",
    "STRING": "string",
    "TIMESTAMP": "string",
}

SCHEMA_REF_PREFIX = "#/components/schemas/"


def value_type(component: str, field: str, data_type: str) -> str:
    """What a field's value is: its enum when it has one, else its JSON type."""
    enum = field_enum(component, field)
    return enum.__name__ if enum is not None else JSON_TYPES[data_type]


def stamped_schema_name(value_type: str) -> str:
    return f"stamped{stringcase.capitalcase(value_type)}"


def stamped_schema(value_type: str, value: dict[str, Any]) -> dict[str, Any]:
    """Every AMCS value is published as {"Value": 1.0, "TimeStamp": "timestamp", ...}."""
    return {
        "title": stamped_schema_name(value_type),
        "type": "object",
        "properties": {
            "Value": value,
            "TimeStamp": {"type": "string", "format": "date-time"},
        },
        "required": ["Value", "TimeStamp"],
    }


def enum_schema_name(enum: type[IntEnum]) -> str:
    """Create unique name to tell it apart from the component schemas, which can share an enum's name."""
    return f"enum{enum.__name__}"


def enum_schema(enum: type[IntEnum]) -> dict[str, Any]:
    """An integer enum whose values are named, as named constants."""
    return {
        "title": enum.__name__,
        "type": "integer",
        "oneOf": [{"const": member.value, "title": member.name} for member in enum],
    }


def component_name(component: str) -> str:
    # Not stringcase.pascalcase, which keeps the underscore before a digit (`Dc_700vBreaker`).
    return "".join(word.capitalize() for word in component.split("_"))


def component_schema(name: str, fields: dict[str, str]) -> dict[str, Any]:
    return {
        "title": stringcase.titlecase(name),
        "type": "object",
        "properties": {
            field: {
                "$ref": SCHEMA_REF_PREFIX
                + stamped_schema_name(value_type(name, field, data_type))
            }
            for field, data_type in fields.items()
        },
    }


def address(topic: str) -> str:
    root, _, rest = topic.partition("/")
    if root != TOPIC_ROOT:
        raise ValueError(f"Topic {topic!r} is not under {TOPIC_ROOT!r}")
    return f"{TOPIC_ROOT}/{rest}"


def key(topic: ManagedTopic) -> str:
    return f"{topic.system_name}.{topic.module_name}.{topic.technical_name}"


# The word boundaries of the bridge's sanitize_to_graphql_name (zero-mqtt-graphql/src/naming.rs):
# lower to upper case, the end of an acronym, and a digit to a letter.
GRAPHQL_WORD_BOUNDARY = re.compile(
    r"(?<=[a-z])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])|(?<=[0-9])(?=[A-Za-z])"
)


def graphql_words(name: str) -> tuple[str, ...]:
    """Keys the bridge serves under the same GraphQL field name share these words."""
    return tuple(
        word.lower()
        for part in re.split(r"[^0-9A-Za-z]+", name)
        for word in GRAPHQL_WORD_BOUNDARY.split(part)
        if word
    )


def without_colliding_names(fields: dict[str, str], owner: str) -> dict[str, str]:
    """The fields, without those whose GraphQL names collide.

    The bridge names a field after its key, so two keys that differ only in
    case or punctuation (e.g. Tank_Level_Sensor and Tank_level_sensor, or
    TC_DesiredTemperature and TC_Desired_Temperature) would stop it; neither
    can be told apart, so both are left out.
    """
    by_words: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for name in fields:
        by_words[graphql_words(name)].append(name)
    for names in by_words.values():
        if len(names) > 1:
            logger.warning(
                "Leaving out fields of %s whose GraphQL names collide: %s",
                owner,
                ", ".join(sorted(names)),
            )
    return {
        names[0]: fields[names[0]] for names in by_words.values() if len(names) == 1
    }


def served_fields(topic: IOTopic) -> dict[str, str]:
    """The fields of a topic, without those whose GraphQL names collide."""
    # A key listed more than once (e.g. per yard tag) is one field on the wire.
    return without_colliding_names(
        {field.name: field.data_type for field in topic.fields}, topic.topic
    )


def _merge_component_fields(
    existing: dict[str, Any] | None, fields: dict[str, Any], topic: ManagedTopic
) -> dict[str, Any]:
    """The union of a component's fields, keeping the first type of a field typed twice."""
    if existing is None:
        return fields

    conflicting = sorted(
        name
        for name, data_type in fields.items()
        if name in existing and existing[name] != data_type
    )
    if conflicting:
        logger.warning(
            "Fields of component '%s' on topic '%s' have another type than before, keeping the first: %s",
            topic.component,
            topic.topic.topic,
            ", ".join(conflicting),
        )
    return existing | {
        name: data_type for name, data_type in fields.items() if name not in existing
    }


def extract_schemas(
    topics: list[ManagedTopic],
) -> dict[str, dict[str, Any]]:
    component_types: dict[str, dict[str, Any]] = {}
    for topic in topics:
        component_types[topic.component] = _merge_component_fields(
            component_types.get(topic.component),
            served_fields(topic.topic),
            topic,
        )

    # Topics of one component can name a field differently (TC_DesiredTemperature and
    # TC_Desired_Temperature), which the component's GraphQL type can't hold both of.
    component_fields = {
        component: without_colliding_names(fields, component)
        for component, fields in component_types.items()
    }

    all_fields = [
        (field, data_type)
        for fields in component_fields.values()
        for field, data_type in fields.items()
    ]
    enums = sorted(
        {
            enum
            for component, fields in component_fields.items()
            for field in fields
            if (enum := field_enum(component, field))
        },
        key=lambda enum: enum.__name__,
    )
    values = {
        json_type: {"type": json_type}
        for json_type in sorted({JSON_TYPES[data_type] for _, data_type in all_fields})
    } | {
        enum.__name__: {"$ref": SCHEMA_REF_PREFIX + enum_schema_name(enum)}
        for enum in enums
    }

    return (
        {
            component_name(component): component_schema(component, fields)
            for component, fields in component_fields.items()
        }
        | {enum_schema_name(enum): enum_schema(enum) for enum in enums}
        | {
            stamped_schema_name(name): stamped_schema(name, value)
            for name, value in values.items()
        }
    )


def channel(topic: ManagedTopic, device_yard_tag: str | None = None) -> dict[str, Any]:
    yard_tag = topic.topic.yard_tag or device_yard_tag
    return {
        "address": address(topic.topic.topic),
        "x-zero-yard-tag": yard_tag.replace("_", "-") if yard_tag else None,
        "x-zero-component-type": topic.component,
        **({"x-zero-valve-type": topic.valve_type} if topic.valve_type else {}),
        "messages": {
            "message": {
                "payload": {
                    "$ref": f"{SCHEMA_REF_PREFIX}{component_name(topic.component)}"
                },
                "x-ttl": CHANNEL_TTL,
            }
        },
    }


def build_asyncapi(io_result: IOResult) -> dict[str, Any]:
    managed_topics, _, _ = extract_managed_topics(io_result.topics)

    topics = sorted(managed_topics + EXTRA_TOPICS, key=lambda topic: topic.topic.topic)

    subscribe_channels: dict[str, dict[str, Any]] = {
        f"subscribe{system}": {
            "address": f"marpower/{system}/#",
            "messages": {},
        }
        for system in SYSTEMS
    }
    # TODO: the IO-list export gives a yard tag per wired IO point, so system 45's devices, whose
    # values come from the PMS and the PLCs, have none there. Until Marpower puts a yard tag per
    # device in the export, the Spec falls back to the hand-kept device metadata CSV, which has
    # them for only a few devices (the uGrid inverters and shore converters from thrs-control).
    device_yard_tags = {
        device.topic: device.yard_tag for device in read_devices() if device.yard_tag
    }
    channels = {
        key(topic): channel(topic, device_yard_tags.get(topic.topic.topic))
        for topic in topics
    }

    subscribe_operations = {
        f"subscribe{system}": {
            "action": "send",
            "channel": {"$ref": f"#/channels/subscribe{system}"},
        }
        for system in SYSTEMS
    }
    operations = {
        key(topic): {
            "action": "send",
            "channel": {"$ref": f"#/channels/{key(topic)}"},
        }
        for topic in topics
    }

    schemas = extract_schemas(topics)

    return {
        "asyncapi": "3.0.0",
        "info": {"title": "MarPower AMCS", "version": "1.0.0"},
        "defaultContentType": "application/json",
        "channels": subscribe_channels | channels,
        "operations": subscribe_operations | operations,
        "components": {"schemas": schemas},
    }
