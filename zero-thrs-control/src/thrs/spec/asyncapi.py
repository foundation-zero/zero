"""The AsyncAPI 3.0 document of the THRS control system.

Channels are recorded from the runtime's own channel wiring, so the document cannot drift from it.
"""

import logging
from collections.abc import Sequence
from typing import Any, override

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
    DefsRef,
    GenerateJsonSchema,
    JsonSchemaKeyT,
    JsonSchemaMode,
    JsonSchemaValue,
    models_json_schema,
)
from pydantic_core import core_schema

from thrs.input_output.base import ThrsValues
from thrs.orchestration.config import Config
from thrs.runtime.descriptions.simulation import Mode
from thrs.spec.recording_connector import TopicMapping, collect_topics

logger = logging.getLogger(__name__)

CHANNEL_TTL = "1h"


# Pydantic writes a bound on a type built on a validated type, such as `Dutypoint` on
# `Ratio`, under its own name (`ge`) rather than as the JSON Schema keyword.
_JSON_SCHEMA_BOUNDS = {
    "ge": "minimum",
    "le": "maximum",
    "gt": "exclusiveMinimum",
    "lt": "exclusiveMaximum",
}


def _with_json_schema_bounds(node: Any) -> Any:
    if isinstance(node, list):
        return [_with_json_schema_bounds(item) for item in node]
    if not isinstance(node, dict):
        return node
    return {
        (
            _JSON_SCHEMA_BOUNDS.get(key, key)
            if isinstance(value, int | float) and not isinstance(value, bool)
            else key
        ): _with_json_schema_bounds(value)
        for key, value in node.items()
    }


class _SpecJsonSchema(GenerateJsonSchema):
    """Writes each enum as named constants and every bound as a JSON Schema keyword.

    Named constants, a `oneOf` of `const` with `title`, are the standard JSON
    Schema way to name enum values, in place of a bare `enum`. With them, the
    MQTT GraphQL bridge exposes an integer enum such as `PumpControlMode` as a
    GraphQL enum rather than a plain `Int`.
    """

    @override
    def generate(
        self, schema: core_schema.CoreSchema, mode: JsonSchemaMode = "validation"
    ) -> JsonSchemaValue:
        return _with_json_schema_bounds(super().generate(schema, mode))

    @override
    def generate_definitions(
        self,
        inputs: Sequence[tuple[JsonSchemaKeyT, JsonSchemaMode, core_schema.CoreSchema]],
    ) -> tuple[
        dict[tuple[JsonSchemaKeyT, JsonSchemaMode], JsonSchemaValue],
        dict[DefsRef, JsonSchemaValue],
    ]:
        schemas, definitions = super().generate_definitions(inputs)
        return (
            {key: _with_json_schema_bounds(schema) for key, schema in schemas.items()},
            {
                key: _with_json_schema_bounds(schema)
                for key, schema in definitions.items()
            },
        )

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


def _build_asyncapi(
    title: str, version: str, mode: Mode, topics: list[TopicMapping]
) -> AsyncAPI3:
    """The document for the registered (template, direction) groups."""
    payloads: list[tuple[type[ThrsValues], JsonSchemaMode]] = [
        (topic_data.payload_type, "serialization") for topic_data in topics
    ]
    schema_map, defs = models_json_schema(
        payloads,
        by_alias=True,
        ref_template="#/components/schemas/{model}",
        schema_generator=_SpecJsonSchema,
    )
    schemas = defs.get("$defs", {})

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
        message_key = _message_key(topic_data.payload_type)
        operation_key = _operation_key(topic_data)
        channel_key = _channel_key(topic_data.topic)
        channel_ref = f"#/channels/{channel_key}"
        message_ref = f"#/components/messages/{message_key}"

        if message_key not in messages:
            json_schema = schema_map[(topic_data.payload_type, "serialization")]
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
                "Channel id %s is already taken, this should not happen", channel_key
            )

        if operation_key in operations:
            logger.warning(
                "Operation id %s is already taken, this should not happen",
                operation_key,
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

    return _build_asyncapi(title, version, mode, topics)
