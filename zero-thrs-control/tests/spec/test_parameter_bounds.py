from typing import Any

import pytest

from thrs.control.modules.dc.control import DcParameters
from thrs.control.modules.dhw.control import DhwParameters
from thrs.control.modules.drives.control import DrivesParameters
from thrs.input_output.base import ThrsValues
from thrs.spec.asyncapi import _NamedEnumsJsonSchema


def _resolve(schema: dict[str, Any], definitions: dict[str, Any]) -> dict[str, Any]:
    if "$ref" not in schema:
        return schema
    ref = schema["$ref"].split("/")[-1]
    keywords = {key: value for key, value in schema.items() if key != "$ref"}
    return {**_resolve(definitions[ref], definitions), **keywords}


def _numeric_properties(
    parameters: type[ThrsValues],
) -> dict[str, dict[str, Any]]:
    schema = parameters.model_json_schema(schema_generator=_NamedEnumsJsonSchema)
    definitions = schema.get("$defs", {})
    resolved = {
        name: _resolve(property_schema, definitions)
        for name, property_schema in schema["properties"].items()
    }
    return {
        name: property_schema
        for name, property_schema in resolved.items()
        if property_schema.get("type") in ("number", "integer")
    }


@pytest.mark.parametrize("parameters", [DhwParameters, DcParameters, DrivesParameters])
def test_every_numeric_parameter_states_both_bounds(parameters: type[ThrsValues]):
    unbounded = {
        name: schema
        for name, schema in _numeric_properties(parameters).items()
        if not ({"minimum", "exclusiveMinimum"} & schema.keys())
        or not ({"maximum", "exclusiveMaximum"} & schema.keys())
    }

    assert not unbounded
