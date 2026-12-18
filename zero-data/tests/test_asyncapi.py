from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
from structlog.testing import capture_logs

from zero_data.asyncapi import (
    JSON_TYPES,
    SCHEMA_REF_PREFIX,
    build_asyncapi,
    channel,
    component_name,
    extract_schemas,
    graphql_words,
    key,
    served_fields,
)
from zero_data.io_list import read_io_list
from zero_data.io_list.enums import ENUMS
from zero_data.io_list.managed_topics import (
    ComponentType,
    ManagedTopic,
    ValveType,
    extract_managed_topics,
    extract_parts,
)
from zero_data.io_list.types import IOResult, IOTopic, IOValue


@pytest.fixture(scope="module")
def io_result() -> IOResult:
    return read_io_list([Path("io_lists/io-list ~ help ~ totals.xlsx")], "marpower")


@pytest.fixture(scope="module")
def managed_topics(io_result: IOResult) -> list[ManagedTopic]:
    managed_topics, *_ = extract_managed_topics(io_result.topics)

    return managed_topics


@pytest.fixture(scope="module")
def document(io_result: IOResult) -> dict[str, Any]:
    return build_asyncapi(io_result)


def test_every_topic_has_one_channel_and_one_receive_operation(
    managed_topics: list[ManagedTopic], document: dict[str, Any]
):
    keys = {key(topic) for topic in managed_topics}

    assert set(document["channels"]) > keys
    assert set(document["operations"]) > keys
    for operation_key, operation in document["operations"].items():
        assert operation["action"] == "send"
        assert operation["channel"] == {"$ref": f"#/channels/{operation_key}"}


def test_every_field_is_a_stamped_value_of_its_data_type(
    managed_topics: list[ManagedTopic], document: dict[str, Any]
):
    schemas = document["components"]["schemas"]
    names_by_component: dict[str, set[str]] = defaultdict(set)
    for topic in managed_topics:
        names_by_component[topic.component] |= set(served_fields(topic.topic))
    names_colliding_within_component = {
        component: {
            name
            for name in names
            if any(
                other != name and graphql_words(other) == graphql_words(name)
                for other in names
            )
        }
        for component, names in names_by_component.items()
    }
    for topic in managed_topics:
        message_payload = document["channels"][key(topic)]["messages"]["message"][
            "payload"
        ]
        payload = (
            schemas[message_payload["$ref"].removeprefix(SCHEMA_REF_PREFIX)]
            if "$ref" in message_payload
            else message_payload
        )

        left_out = set(served_fields(topic.topic)) - set(payload["properties"])
        assert left_out <= names_colliding_within_component[topic.component]
        for field in topic.topic.fields:
            if field.name in left_out:
                continue
            ref = payload["properties"][field.name]["$ref"]
            stamped = schemas[ref.removeprefix(SCHEMA_REF_PREFIX)]
            assert set(stamped["properties"]) == {"Value", "TimeStamp"}
            value = stamped["properties"]["Value"]
            if "$ref" in value:
                value = schemas[value["$ref"].removeprefix(SCHEMA_REF_PREFIX)]
            assert value["type"] == JSON_TYPES[field.data_type]


@pytest.mark.parametrize(
    ("component", "field", "enum"),
    [
        (ComponentType.AMCS_MODE, "Mode", "AmcsMode"),
        (ComponentType.PUMP, "CC_ControlMode", "PumpControlMode"),
    ],
)
def test_enum_fields_have_named_values(component: ComponentType, field: str, enum: str):
    topic = ManagedTopic(
        "500000-thrs",
        "dhw",
        "dhw-thing",
        component,
        IOTopic("marpower/500000-thrs/dhw/dhw-thing", [IOValue(field, "INTEGER")]),
    )

    schemas = extract_schemas([topic])

    payload = schemas[component_name(component)]
    assert payload["properties"][field] == {"$ref": f"{SCHEMA_REF_PREFIX}stamped{enum}"}
    assert schemas[f"stamped{enum}"]["properties"]["Value"] == {
        "$ref": f"{SCHEMA_REF_PREFIX}enum{enum}"
    }
    assert schemas[f"enum{enum}"]["type"] == "integer"
    assert schemas[f"enum{enum}"]["oneOf"] == [
        {"const": member.value, "title": member.name}
        for member in ENUMS[component][field]
    ]


@pytest.mark.parametrize(
    ("component", "field"),
    [(ComponentType.PUMP, "Mode"), (ComponentType.AMCS_MODE, "CC_ControlMode")],
)
def test_enum_fields_of_other_components_stay_integers(
    component: ComponentType, field: str
):
    topic = ManagedTopic(
        "500000-thrs",
        "dhw",
        "dhw-thing",
        component,
        IOTopic("marpower/500000-thrs/dhw/dhw-thing", [IOValue(field, "INTEGER")]),
    )

    schemas = extract_schemas([topic])

    payload = schemas[component_name(component)]
    assert payload["properties"][field] == {
        "$ref": f"{SCHEMA_REF_PREFIX}stampedInteger"
    }
    assert not any(name.startswith("enum") for name in schemas)


@pytest.mark.parametrize(
    ("technical_name", "valve_type"),
    [
        ("dhw-mix-boosting", ValveType.MIX),
        ("dhw-switch-aft", ValveType.SWITCH),
        ("dhw-flowcontrol-aft", ValveType.FLOW_CONTROL),
    ],
)
def test_valves_carry_their_valve_type(technical_name: str, valve_type: ValveType):
    address = f"marpower/500000-thrs/dhw/{technical_name}"
    topic = extract_parts(IOTopic(address, [IOValue("PositionRel", "REAL")]))

    assert isinstance(topic, ManagedTopic)
    assert channel(topic)["x-zero-valve-type"] == valve_type


def test_other_components_have_no_valve_type():
    address = "marpower/500000-thrs/dhw/dhw-flow-dc"
    topic = extract_parts(IOTopic(address, [IOValue("Flow", "REAL")]))

    assert isinstance(topic, ManagedTopic)
    assert "x-zero-valve-type" not in channel(topic)


def test_flow_meters_that_measure_only_a_flow_have_their_own_schema():
    meter = "marpower/500000-thrs/dhw/dhw-flow-dc"
    flow_meter = extract_parts(
        IOTopic(meter, [IOValue(name, "REAL") for name in ("Flow", "Temperature")])
    )
    flow_only_meter = extract_parts(IOTopic(meter, [IOValue("Flow", "REAL")]))
    assert isinstance(flow_meter, ManagedTopic)
    assert isinstance(flow_only_meter, ManagedTopic)

    schemas = extract_schemas([flow_meter, flow_only_meter])

    assert flow_meter.component == ComponentType.FLOW
    assert flow_only_meter.component == ComponentType.FLOW_ONLY
    assert set(schemas["Flow"]["properties"]) == {"Flow", "Temperature"}
    assert set(schemas["FlowOnly"]["properties"]) == {"Flow"}


@pytest.mark.parametrize(
    ("channel_key", "address", "component", "fields"),
    [
        (
            "propulsion.drive.pcs-aft-ara1",
            "marpower/150000-propulsion/pcs-aft-ara1",
            "Drive",
            {"VpEnable", "TempPowerStage", "Power"},
        ),
        (
            "propulsion.pcs.pcs-fwd",
            "marpower/150000-propulsion/pcs-fwd",
            "Pcs",
            {"PropellorSailingMode"},
        ),
    ],
)
def test_extra_devices_are_named_by_the_proposal_at_their_address(
    document: dict[str, Any],
    channel_key: str,
    address: str,
    component: str,
    fields: set[str],
):
    device = document["channels"][channel_key]

    assert device["address"] == address
    assert device["messages"]["message"]["payload"] == {
        "$ref": f"{SCHEMA_REF_PREFIX}{component}"
    }
    schema = document["components"]["schemas"][component]
    assert set(schema["properties"]) == fields
    assert document["operations"][channel_key]["action"] == "send"


@pytest.mark.parametrize(
    ("address", "channel_key", "component"),
    [
        (
            "marpower/45-battery/pack/05-41-1",
            "battery.pack.05-41-1",
            ComponentType.BATTERY_PACK,
        ),
        (
            "marpower/45-dc-700v/dc-switch/05-71-q101",
            "dc_700v.dc-switch.05-71-q101",
            ComponentType.DC_700V_DC_SWITCH,
        ),
        (
            "marpower/45-dc-ac/inverter/05-11-u101",
            "dc_ac.inverter.05-11-u101",
            ComponentType.CONVERTER,
        ),
        (
            "marpower/45-dc-350v/temperature-sensor/02-71-r102",
            "dc_350v.temperature-sensor.02-71-r102",
            ComponentType.TEMPERATURE,
        ),
        (
            "marpower/45-amcs/general",
            "amcs.general.general",
            ComponentType.AMCS_GENERAL,
        ),
    ],
)
def test_a_two_digit_system_names_the_kind_in_the_address(
    address: str, channel_key: str, component: ComponentType
):
    topic = extract_parts(IOTopic(address, [IOValue("Value", "REAL")]))

    assert isinstance(topic, ManagedTopic)
    assert key(topic) == channel_key
    assert topic.component == component


@pytest.mark.parametrize(
    ("address", "reason"),
    [
        ("marpower/45-battery/rack/05-41-1", "Component is not of known type"),
        ("marpower/45-amcs/plc/keb1/Command", "Too many topic parts"),
    ],
)
def test_a_two_digit_system_topic_of_another_kind_or_depth_is_invalid(
    address: str, reason: str
):
    assert extract_parts(IOTopic(address, [IOValue("Value", "REAL")])) == reason


def test_every_system_45_topic_of_the_io_list_is_in_the_spec(
    io_result: IOResult, document: dict[str, Any]
):
    addresses = {
        topic.topic
        for topic in io_result.topics
        if topic.topic.startswith("marpower/45-")
    }

    assert addresses
    assert addresses <= {
        channel["address"] for channel in document["channels"].values()
    }


@pytest.mark.parametrize(
    ("channel_key", "component", "field"),
    [
        ("battery.pack.05-41-1", "BatteryPack", "StateOfCharge"),
        ("solar.dc-dc-converter.04-31-t101", "DcDcConverter", "HVDCPower"),
        ("dc_700v.dc-switch.05-71-q101", "Dc700vDcSwitch", "Closed"),
        ("dc_24v.breaker.14e1-10f01", "Dc24vBreaker", "OutputCurrent"),
    ],
)
def test_system_45_devices_serve_their_values(
    document: dict[str, Any], channel_key: str, component: str, field: str
):
    payload = document["channels"][channel_key]["messages"]["message"]["payload"]

    assert payload == {"$ref": f"{SCHEMA_REF_PREFIX}{component}"}
    assert field in document["components"]["schemas"][component]["properties"]


@pytest.mark.parametrize(
    ("channel_key", "yard_tag"),
    [
        ("dc_ac.inverter.05-11-u101", "45002081"),
        ("dc_700v.shore-converter.07-11-tbc1a", "45002001"),
        ("battery.compartment.ps-fwd", "45008026-1"),
    ],
)
def test_system_45_devices_have_the_yard_tag_of_the_export_or_the_device_metadata(
    document: dict[str, Any], channel_key: str, yard_tag: str
):
    assert document["channels"][channel_key]["x-zero-yard-tag"] == yard_tag


def test_the_export_yard_tag_wins_over_the_device_metadata():
    topic = extract_parts(
        IOTopic(
            "marpower/45-battery/compartment/ps-fwd",
            [IOValue("HighTemperature", "BOOLEAN", yard_tag="45008026_1")],
        )
    )
    assert isinstance(topic, ManagedTopic)

    assert channel(topic, "45009999")["x-zero-yard-tag"] == "45008026-1"


def test_document_does_not_depend_on_io_list_order(io_result: IOResult):
    reversed_result = IOResult(io_result.io_list, list(reversed(io_result.topics)))

    assert build_asyncapi(reversed_result) == build_asyncapi(io_result)


def test_fields_whose_graphql_names_collide_are_both_left_out():
    topic = IOTopic(
        "marpower/280000-hydraulic-sail/hydraulics",
        [
            IOValue("Tank_Level_Sensor", "BOOLEAN"),
            IOValue("Tank_level_sensor", "INTEGER"),
            IOValue("Pressure", "REAL"),
            IOValue("Temperature", "REAL", yard_tag="50001038-41"),
            IOValue("Temperature", "REAL", yard_tag="50001038-42"),
        ],
    )

    with capture_logs() as logs:
        assert list(served_fields(topic)) == ["Pressure", "Temperature"]

    assert {
        "event": "Leaving out fields whose GraphQL names collide",
        "log_level": "warning",
        "owner": "marpower/280000-hydraulic-sail/hydraulics",
        "fields": ["Tank_Level_Sensor", "Tank_level_sensor"],
    } in logs


def valve(technical_name: str, fields: list[IOValue]) -> ManagedTopic:
    return ManagedTopic(
        "500000-thrs",
        "dc",
        technical_name,
        ComponentType.VALVE,
        IOTopic(f"marpower/500000-thrs/dc/{technical_name}", fields),
    )


def test_a_component_schema_has_the_fields_of_all_its_topics():
    with capture_logs() as logs:
        schemas = extract_schemas(
            [
                valve("dc-switch-aft1", [IOValue("Position", "REAL")]),
                valve(
                    "dc-mix-exchanger",
                    [
                        IOValue("Position", "INTEGER"),
                        IOValue("TC_DesiredTemperature", "REAL"),
                    ],
                ),
            ]
        )

    properties = schemas[component_name(ComponentType.VALVE)]["properties"]
    assert list(properties) == ["Position", "TC_DesiredTemperature"]
    assert properties["Position"] == {"$ref": f"{SCHEMA_REF_PREFIX}stampedNumber"}
    assert {
        "event": "Component fields have another type than before, keeping the first",
        "log_level": "warning",
        "component": ComponentType.VALVE,
        "topic": "marpower/500000-thrs/dc/dc-mix-exchanger",
        "fields": ["Position"],
    } in logs


def test_no_schema_has_two_fields_with_one_graphql_name(document: dict[str, Any]):
    for name, schema in document["components"]["schemas"].items():
        words = [graphql_words(field) for field in schema.get("properties", {})]
        assert len(words) == len(set(words)), name


def test_fields_named_differently_by_topics_of_a_component_are_both_left_out():
    with capture_logs() as logs:
        schemas = extract_schemas(
            [
                valve("dc-mix-exchanger", [IOValue("TC_DesiredTemperature", "REAL")]),
                valve("hot-mix-pcm", [IOValue("TC_Desired_Temperature", "REAL")]),
            ]
        )

    assert schemas[component_name(ComponentType.VALVE)]["properties"] == {}
    assert {
        "event": "Leaving out fields whose GraphQL names collide",
        "log_level": "warning",
        "owner": ComponentType.VALVE,
        "fields": ["TC_DesiredTemperature", "TC_Desired_Temperature"],
    } in logs


def bridge_name(words: tuple[str, ...]) -> str:
    """The name sanitize_to_graphql_name in zero-mqtt-graphql/src/naming.rs makes of these words."""
    joined = "".join(
        ("_" if index and words[index - 1][-1].isdigit() and word[0].isdigit() else "")
        + (word if index == 0 else word.capitalize())
        for index, word in enumerate(words)
    )
    return f"_{joined}" if joined[:1].isdigit() else joined


@pytest.mark.parametrize(
    ("raw", "graphql_name"),
    [
        ("a/b/c", "aBC"),
        ("my-topic", "myTopic"),
        ("123abc", "_123Abc"),
        ("a/-b", "aB"),
        ("my_field_name", "myFieldName"),
        ("94455001-26", "_94455001_26"),
        ("Hello", "hello"),
        ("TC_DesiredTemperature", "tcDesiredTemperature"),
        ("TC_Desired_Temperature", "tcDesiredTemperature"),
    ],
)
def test_graphql_words_split_a_key_as_the_bridge_does(raw: str, graphql_name: str):
    assert bridge_name(graphql_words(raw)) == graphql_name
