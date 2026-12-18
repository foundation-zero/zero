"""The AsyncAPI 3.0 document of the A+T values, as Vector republishes them.

Several A+T devices send the same quantity and disagree; A+T's processor
combines them into one answer, so the document describes only its fields.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import structlog

from zero_data.io_list.types import IOResult

logger = structlog.stdlib.get_logger(__name__)

SENDER = "atprocessor_0"
FIELDS_FILE = Path("io_lists/atpx/atprocessor_fields.json")

# Short, so a dead sensor doesn't look live.
CHANNEL_TTL = "30s"

MESSAGE_SCHEMA = "value"

SUBSCRIBE_CHANNEL = "subscribeAtprocessor"


def read_fields(path: Path) -> list[str]:
    return json.loads(path.read_text())["fields"]


def address(field: str) -> str:
    return f"atpx/processed/{field}/{SENDER}"


def message_schema() -> dict[str, Any]:
    """Vector's envelope: the resolved field and sender names, the raw A+T topic and the value."""
    return {
        "title": "A+T value",
        "type": "object",
        "properties": {
            "field": {"type": "string"},
            "sender": {"type": "string"},
            "topic": {"type": "string"},
            "timestamp": {"type": "string", "format": "date-time"},
            "value": {"type": "number"},
        },
        "required": ["field", "sender", "topic", "timestamp", "value"],
    }


def channel(field: str) -> dict[str, Any]:
    return {
        "address": address(field),
        "messages": {
            "message": {
                "payload": {"$ref": f"#/components/schemas/{MESSAGE_SCHEMA}"},
                "x-ttl": CHANNEL_TTL,
            }
        },
    }


def check_fields(io_result: IOResult, fields: list[str]) -> None:
    """Fail on a field A+T doesn't define or listed twice; warn on a name shared by field ids."""
    ids_by_field: defaultdict[str, list[int]] = defaultdict(list)
    for field_id, field in io_result.io_list.select("id", "key").iter_rows():
        ids_by_field[field].append(field_id)

    if unknown := sorted(set(fields) - ids_by_field.keys()):
        raise ValueError(f"Not in the A+T field list: {', '.join(unknown)}")
    if repeated := sorted(
        field for field, count in Counter(fields).items() if count > 1
    ):
        raise ValueError(f"Listed more than once: {', '.join(repeated)}")

    for field in fields:
        if len(ids := ids_by_field[field]) > 1:
            logger.warning(
                "Field ids share a name; its channel carries whichever of them the sender sends",
                field_ids=ids,
                field=field,
                sender=SENDER,
            )


def build_asyncapi(io_result: IOResult, fields: list[str]) -> dict[str, Any]:
    check_fields(io_result, fields)

    channels = {field: channel(field) for field in sorted(fields)}
    operations = {
        name: {"action": "send", "channel": {"$ref": f"#/channels/{name}"}}
        for name in [SUBSCRIBE_CHANNEL, *channels]
    }

    return {
        "asyncapi": "3.0.0",
        "info": {"title": "A+T processor", "version": "1.0.0"},
        "defaultContentType": "application/json",
        "channels": {
            SUBSCRIBE_CHANNEL: {"address": address("+"), "messages": {}},
            **channels,
        },
        "operations": operations,
        "components": {"schemas": {MESSAGE_SCHEMA: message_schema()}},
    }
