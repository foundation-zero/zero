"""The AsyncAPI 3.0 document of the THRS control system.

Channels are recorded from the runtime's own channel wiring, so the document cannot drift from it.
"""

from typing import Any, override

import structlog
from asyncapi3 import AsyncAPI3
from asyncapi3.models import (
    Channel,
    Channels,
    Components,
    Info,
    Message,
    Messages,
    Operation,
    Operations,
    Reference,
    Schema,
    Schemas,
    Server,
    Servers,
)
from pydantic.json_schema import (
    GenerateJsonSchema,
    JsonSchemaMode,
    JsonSchemaValue,
    models_json_schema,
)
from pydantic_core import core_schema

from thrs.input_output.base import ThrsValues
from thrs.orchestration.config import Config
from thrs.runtime.descriptions.simulation import MODES, Mode
from thrs.spec.recording_connector import TopicMapping, collect_topics

logger = structlog.stdlib.get_logger(__name__)

CHANNEL_TTL = "1h"


class _NamedEnumsJsonSchema(GenerateJsonSchema):
    """Writes each enum as named constants: a `oneOf` of `const` with `title`.

    This is the standard JSON Schema way to name enum values, in place of a
    bare `enum`. With it, the MQTT GraphQL bridge exposes an integer enum such
    as `PumpControlMode` as a GraphQL enum rather than a plain `Int`.
    """

    @override
    def enum_schema(self, schema: core_schema.EnumSchema) -> JsonSchemaValue:
        result = super().enum_schema(schema)
        values = result.pop("enum")
        result["oneOf"] = [
            {"const": value, "title": member.name}
            for value, member in zip(values, schema["members"], strict=True)
        ]
        return result


def _channel_key(topic: str) -> str:
    return topic.replace("/", "_")


def _operation_key(topic: TopicMapping) -> str:
    return topic.topic.replace("/", "_")


def _message_key(payload_type: type[ThrsValues]) -> str:
    return payload_type.__name__.replace("[", "").replace("]", "")


type PayloadUnions = dict[str, list[type[ThrsValues]]]


def _simulation_unions(modes: list[Mode]) -> PayloadUnions:
    """The simulator's messages: each Mode publishes its own part of them."""
    descriptions = [
        mode.simulation_description
        for mode in modes
        if mode.simulation_description is not None
    ]
    return {
        "SimulationInputs": [
            type(description.simulation_inputs) for description in descriptions
        ],
        "SimulationOutputs": [
            description.simulation_outputs_cls for description in descriptions
        ],
    }


def _union_schema(name: str, member_schemas: list[dict[str, Any]]) -> dict[str, Any]:
    """One object schema with every member's properties, none of them required."""
    properties: dict[str, Any] = {}
    for member_schema in member_schemas:
        for key, property_schema in member_schema["properties"].items():
            if properties.setdefault(key, property_schema) != property_schema:
                raise ValueError(f"{name}.{key} differs between its members")
    return {"title": name, "type": "object", "properties": properties}


def _schema_name(ref_schema: JsonSchemaValue) -> str:
    return ref_schema["$ref"].rsplit("/", 1)[-1]


def _build_asyncapi(
    title: str,
    version: str,
    mode: Mode,
    topics: list[TopicMapping],
    unions: PayloadUnions,
) -> AsyncAPI3:
    """The document for the registered (template, direction) groups.

    A topic whose payload is a member of a union gets the union as its message.
    """
    union_members = [member for members in unions.values() for member in members]
    payloads: list[tuple[type[ThrsValues], JsonSchemaMode]] = [
        (payload_type, "serialization")
        for payload_type in dict.fromkeys(
            [topic_data.payload_type for topic_data in topics] + union_members
        )
    ]
    schema_map, defs = models_json_schema(
        payloads,
        by_alias=True,
        ref_template="#/components/schemas/{model}",
        schema_generator=_NamedEnumsJsonSchema,
    )
    member_schema_names = {
        member: _schema_name(schema_map[(member, "serialization")])
        for member in union_members
    }
    all_schemas = defs.get("$defs", {})
    schemas = {
        name: schema
        for name, schema in all_schemas.items()
        if name not in member_schema_names.values()
    } | {
        union_name: _union_schema(
            union_name, [all_schemas[member_schema_names[member]] for member in members]
        )
        for union_name, members in unions.items()
    }
    union_names = {
        member: union_name
        for union_name, members in unions.items()
        for member in members
    }

    channels: dict[str, Channel | Reference] = {}
    channels.update(
        {
            f"thrs_controller_{module}": Channel(
                address=f"thrs/controller/{module}/#",
                **{"x-ttl": CHANNEL_TTL},
            )
            for module in mode.control_modules
        }
    )

    operations: dict[str, Operation | Reference] = {}
    operations.update(
        {
            f"subscribe_{module}": Operation(
                action="send",
                channel=Reference(**{"$ref": f"#/channels/thrs_controller_{module}"}),
            )
            for module in mode.control_modules
        }
    )

    messages: dict[str, Message | Reference] = {}
    for topic_data in sorted(topics, key=lambda topic: topic.topic):
        union_name = union_names.get(topic_data.payload_type)
        message_key = union_name or _message_key(topic_data.payload_type)
        operation_key = _operation_key(topic_data)
        channel_key = _channel_key(topic_data.topic)
        channel_ref = f"#/channels/{channel_key}"
        message_ref = f"#/components/messages/{message_key}"

        if message_key not in messages:
            json_schema: JsonSchemaValue = (
                {"$ref": f"#/components/schemas/{union_name}"}
                if union_name is not None
                else schema_map[(topic_data.payload_type, "serialization")]
            )
            messages[message_key] = Message(
                payload=Schema(**json_schema),
                **{
                    "x-zero-component-type": topic_data.component_type,
                },
            )

        operation = Operation(
            action=topic_data.direction, channel=Reference(**{"$ref": channel_ref})
        )

        extensions: dict[str, Any] = {
            "x-ttl": CHANNEL_TTL,
            "x-zero-component-type": topic_data.component_type,
        }
        if topic_data.yard_tag:
            extensions["x-zero-yard-tag"] = topic_data.yard_tag
        channel = Channel(
            address=topic_data.topic,
            messages=Messages(root={"message": Reference(**{"$ref": message_ref})}),
            **extensions,
        )

        if channel_key in channels:
            logger.warning(
                "Channel id is already taken, this should not happen",
                channel_id=channel_key,
            )

        if operation_key in operations:
            logger.warning(
                "Operation id is already taken, this should not happen",
                operation_id=operation_key,
            )

        channels[channel_key] = channel
        operations[operation_key] = operation

    return AsyncAPI3(
        asyncapi="3.0.0",
        info=Info(title=title, version=version),
        defaultContentType="application/json",
        servers=Servers(
            {
                "broker": Server(
                    host="localhost",
                    protocol="mqtt",
                    protocolVersion="5.0",
                )
            }
        ),
        channels=Channels(root=channels),
        operations=Operations(root=operations),
        components=Components(
            messages=Messages(root=messages), schemas=Schemas(root=schemas)
        ),
    )


def generate_asyncapi(
    config: Config,
    mode: Mode,
    *,
    title: str = "THRS Control",
    version: str = "1.0.0",
) -> AsyncAPI3:
    topics = collect_topics(config, mode)

    return _build_asyncapi(title, version, mode, topics, _simulation_unions(MODES))
