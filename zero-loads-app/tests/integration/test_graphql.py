import asyncio
import json
from collections.abc import Callable
from contextlib import AbstractContextManager
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest
from aiomqtt import Client as MqttClient
from httpx import AsyncClient

from loads.api.dependencies import get_messaging
from loads.registry.registry import VARIABLES
from loads.sensors.at import ApparentWindAngle, ApparentWindSpeed
from loads.sensors.fiber_optic import FiberOptic
from loads.sensors.sail_system import MainCheckstay, PrimaryWinchPs

if TYPE_CHECKING:
    from tests.integration.conftest import ScenarioFactory


def override_messaging():
    mock = Mock()

    mock.get_variable_value = Mock(return_value=42.0)

    return mock


@pytest.fixture(autouse=True)
async def seed_graphql_scenarios(scenario_factory: ScenarioFactory) -> None:
    await scenario_factory.seed_graphql_reference_defaults()
    await scenario_factory.seed_mutation_target_cases()


@pytest.mark.asyncio
async def test_graphql(
    async_client: AsyncClient,
    override_dependency: Callable[
        [Callable[..., object], Callable[..., object]], AbstractContextManager[None]
    ],
):
    with override_dependency(get_messaging, override_messaging):
        response = await async_client.post(
            "/graphql",
            json={
                "query": """
                query {
                    variables(variables: ["main-sheet-load"]) {
                        id
                        reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: starboard, sailset: ["full-main", "full-mizzen", "blade"]}) {
                            alarmLow
                            alarmHigh
                            target
                            warningHigh
                            warningLow
                        }
                        variable {
                            id
                            name
                            unit
                            scaleMin
                            scaleMax
                            scaleMinLabel
                            scaleMaxLabel
                        }
                        actual {
                            id
                            value
                        }
                    }
                }
                """
            },
        )

        assert response.status_code == 200
        assert response.json() == {
            "data": {
                "variables": [
                    {
                        "id": "main-sheet-load",
                        "reference": {
                            "alarmLow": None,
                            "warningLow": None,
                            "target": 9.6,
                            "warningHigh": 13.5,
                            "alarmHigh": 15.0,
                        },
                        "actual": {
                            "id": "main-sheet-load",
                            "value": 42.0,
                        },
                        "variable": {
                            "id": "main-sheet-load",
                            "name": "Sheet",
                            "unit": "tonne",
                            "scaleMin": None,
                            "scaleMax": None,
                            "scaleMinLabel": None,
                            "scaleMaxLabel": None,
                        },
                    },
                ]
            }
        }


@pytest.mark.asyncio
async def test_graphql_symmetry(
    async_client: AsyncClient,
    override_dependency: Callable[
        [Callable[..., object], Callable[..., object]], AbstractContextManager[None]
    ],
):
    with override_dependency(get_messaging, override_messaging):
        response = await async_client.post(
            "/graphql",
            json={
                "query": """
                query {
                    runner_sb: variables(variables: ["main-runner-tail-sb-load"]) {
                        id
                        starboard_wind: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: starboard, sailset: ["full-main", "full-mizzen", "blade"]}) {
                            alarmLow
                            alarmHigh
                            target
                            warningHigh
                            warningLow
                        }
                        port_wind: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: port, sailset: ["full-main", "full-mizzen", "blade"]}) {
                            alarmLow
                            alarmHigh
                            target
                            warningHigh
                            warningLow
                        }
                        variable {
                            id
                            name
                            unit
                            scaleMin
                            scaleMax
                            scaleMinLabel
                            scaleMaxLabel
                        }
                        actual {
                            id
                            value
                        }
                    }
                    runner_ps: variables(variables: ["main-runner-tail-ps-load"]) {
                        id
                        starboard_wind: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: starboard, sailset: ["full-main", "full-mizzen", "blade"]}) {
                            alarmLow
                            alarmHigh
                            target
                            warningHigh
                            warningLow
                        }
                        port_wind: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: port, sailset: ["full-main", "full-mizzen", "blade"]}) {
                            alarmLow
                            alarmHigh
                            target
                            warningHigh
                            warningLow
                        }
                        variable {
                            id
                            name
                            unit
                            scaleMin
                            scaleMax
                            scaleMinLabel
                            scaleMaxLabel
                        }
                        actual {
                            id
                            value
                        }
                    }
                }
                """
            },
        )

        assert response.status_code == 200
        assert response.json() == {
            "data": {
                "runner_sb": [
                    {
                        "id": "main-runner-tail-sb-load",
                        "port_wind": None,
                        "starboard_wind": {
                            "alarmLow": None,
                            "warningLow": None,
                            "target": 17.3,
                            "warningHigh": 23.76,
                            "alarmHigh": 26.4,
                        },
                        "actual": {
                            "id": "main-runner-tail-sb-load",
                            "value": 42.0,
                        },
                        "variable": {
                            "id": "main-runner-tail-sb-load",
                            "name": "Runner Tail SB",
                            "unit": "tonne",
                            "scaleMin": None,
                            "scaleMax": None,
                            "scaleMinLabel": None,
                            "scaleMaxLabel": None,
                        },
                    },
                ],
                "runner_ps": [
                    {
                        "id": "main-runner-tail-ps-load",
                        "port_wind": {
                            "alarmLow": None,
                            "warningLow": None,
                            "target": 17.3,
                            "warningHigh": 23.76,
                            "alarmHigh": 26.4,
                        },
                        "starboard_wind": None,
                        "actual": {
                            "id": "main-runner-tail-ps-load",
                            "value": 42.0,
                        },
                        "variable": {
                            "id": "main-runner-tail-ps-load",
                            "name": "Runner Tail PT",
                            "unit": "tonne",
                            "scaleMin": None,
                            "scaleMax": None,
                            "scaleMinLabel": None,
                            "scaleMaxLabel": None,
                        },
                    },
                ],
            }
        }


@pytest.mark.asyncio
async def test_graphql_load_case_reference_values_per_tack(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                loadCase(case: {awaRange: upwind, awsRange: aws_20_25, tack: port, sailset: ["full-main", "full-mizzen", "blade"]}) {
                    port: referenceValues(tack: port) {
                        id
                    }
                    starboard: referenceValues(tack: starboard) {
                        id
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    load_case = response.json()["data"]["loadCase"]
    assert sorted(value["id"] for value in load_case["port"]) == [
        "main-runner-tail-ps-load",
        "main-sheet-load",
    ]
    assert sorted(value["id"] for value in load_case["starboard"]) == [
        "main-runner-tail-sb-load",
        "main-sheet-load",
    ]


REFERENCE_QUERY = """
query ($awaRange: AwaRange!, $awsRange: AwsRange!) {
    variables(variables: ["main-sheet-load"]) {
        reference(case: {awaRange: $awaRange, awsRange: $awsRange, tack: port, sailset: ["full-main", "full-mizzen", "blade"]}) {
            alarmLow
            warningLow
            target
            warningHigh
            alarmHigh
        }
    }
}
"""


@pytest.mark.asyncio
async def test_graphql_reference_falls_back_to_thresholds_without_load_case(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="main-sheet-load", warning_high=11.0, alarm_high=12.0
    )

    response = await async_client.post(
        "/graphql",
        json={
            "query": REFERENCE_QUERY,
            "variables": {"awaRange": "reaching", "awsRange": "aws_20_25"},
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["variables"][0]["reference"] == {
        "alarmLow": None,
        "warningLow": None,
        "target": None,
        "warningHigh": 11.0,
        "alarmHigh": 12.0,
    }


@pytest.mark.asyncio
async def test_graphql_reference_thresholds_override_thresholds_per_column(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="main-sheet-load",
        alarm_low=0.5,
        warning_high=11.0,
        alarm_high=12.0,
    )

    response = await async_client.post(
        "/graphql",
        json={
            "query": REFERENCE_QUERY,
            "variables": {"awaRange": "upwind", "awsRange": "aws_20_25"},
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["variables"][0]["reference"] == {
        "alarmLow": 0.5,
        "warningLow": None,
        "target": 9.6,
        "warningHigh": 13.5,
        "alarmHigh": 15.0,
    }


@pytest.mark.asyncio
async def test_graphql_load_case_reference_values_include_thresholds(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="mizzen-sheet-load", warning_high=6.0, alarm_high=6.5
    )

    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                loadCase(case: {awaRange: upwind, awsRange: aws_20_25, tack: port, sailset: ["full-main", "full-mizzen", "blade"]}) {
                    referenceValues(tack: starboard) {
                        id
                        target
                        alarmHigh
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert sorted(
        response.json()["data"]["loadCase"]["referenceValues"],
        key=lambda value: value["id"],
    ) == [
        {"id": "main-runner-tail-sb-load", "target": 17.3, "alarmHigh": 26.4},
        {"id": "main-sheet-load", "target": 9.6, "alarmHigh": 15.0},
        {"id": "mizzen-sheet-load", "target": None, "alarmHigh": 6.5},
    ]


@pytest.mark.asyncio
async def test_graphql_set_reference_values(async_client: AsyncClient):
    insert = await async_client.post(
        "/graphql",
        json={
            "query": """
            mutation {
                setReferenceValues(
                    awaRanges: [upwind, reaching]
                    awsRanges: [aws_0_10, aws_10_15]
                    referenceValue: {id: "blade-adjuster-load", target: 100}
                    tack: starboard
                    sailSet: ["full-main", "full-mizzen"]
                )
            }
            """
        },
    )

    assert insert.status_code == 200

    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables(variables: ["blade-adjuster-load"]) {
                    id
                    reaching: reference(case: {awaRange: reaching, awsRange: aws_0_10, tack: starboard, sailset: ["full-main", "full-mizzen"]}) {
                        target
                    }
                    upwind: reference(case: {awaRange: upwind, awsRange: aws_0_10, tack: starboard, sailset: ["full-main", "full-mizzen"]}) {
                        target
                    }
                    upwind_port: reference(case: {awaRange: upwind, awsRange: aws_0_10, tack: port, sailset: ["full-main", "full-mizzen"]}) {
                        target
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "variables": [
                {
                    "id": "blade-adjuster-load",
                    "reaching": {"target": 100.0},
                    "upwind": {"target": 100.0},
                    "upwind_port": None,
                }
            ]
        }
    }


async def _set_reference_value(async_client: AsyncClient, reference_value: str):
    return await async_client.post(
        "/graphql",
        json={
            "query": f"""
            mutation {{
                setReferenceValues(
                    awaRanges: [upwind]
                    awsRanges: [aws_0_10]
                    referenceValue: {reference_value}
                    tack: starboard
                    sailSet: ["full-main", "full-mizzen"]
                )
            }}
            """
        },
    )


async def _upwind_reference(async_client: AsyncClient, variable_id: str):
    response = await async_client.post(
        "/graphql",
        json={
            "query": f"""
            query {{
                variables(variables: ["{variable_id}"]) {{
                    reference(case: {{awaRange: upwind, awsRange: aws_0_10, tack: starboard, sailset: ["full-main", "full-mizzen"]}}) {{
                        target
                        warningHigh
                        alarmHigh
                    }}
                }}
            }}
            """
        },
    )
    return response.json()["data"]["variables"][0]["reference"]


@pytest.mark.asyncio
async def test_graphql_set_reference_values_rejects_a_target_above_the_thresholds(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="blade-adjuster-load", warning_high=11, alarm_high=12
    )

    response = await _set_reference_value(
        async_client, '{id: "blade-adjuster-load", target: 20}'
    )

    assert [error["message"] for error in response.json()["errors"]] == [
        (
            "Invalid target or thresholds for blade-adjuster-load: "
            "target 20 is above warning_high 11; target 20 is above alarm_high 12"
        )
    ]
    assert await _upwind_reference(async_client, "blade-adjuster-load") == {
        "target": None,
        "warningHigh": 11.0,
        "alarmHigh": 12.0,
    }


@pytest.mark.asyncio
async def test_graphql_set_reference_values_rejects_an_override_out_of_order(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="blade-adjuster-load", warning_high=11, alarm_high=12
    )

    response = await _set_reference_value(
        async_client, '{id: "blade-adjuster-load", target: 10, warningHigh: 13}'
    )

    assert [error["message"] for error in response.json()["errors"]] == [
        (
            "Invalid target or thresholds for blade-adjuster-load: "
            "warning_high 13 is above alarm_high 12"
        )
    ]


@pytest.mark.asyncio
async def test_graphql_set_reference_values_accepts_a_target_within_the_thresholds(
    async_client: AsyncClient, scenario_factory: ScenarioFactory
):
    await scenario_factory.create_threshold(
        variable_id="blade-adjuster-load", warning_high=11, alarm_high=12
    )

    response = await _set_reference_value(
        async_client, '{id: "blade-adjuster-load", target: 10}'
    )

    assert "errors" not in response.json()
    assert await _upwind_reference(async_client, "blade-adjuster-load") == {
        "target": 10.0,
        "warningHigh": 11.0,
        "alarmHigh": 12.0,
    }


@pytest.mark.asyncio
async def test_graphql_all_variables(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables {
                    id
                    variable {
                        id
                        name
                        unit
                        scaleMin
                        scaleMax
                        scaleMinLabel
                        scaleMaxLabel
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert len(response.json()["data"]["variables"]) == len(VARIABLES.keys())


@pytest.mark.asyncio
async def test_graphql_variable_duplicates(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                a: variables {
                    id
                    variable {
                        id
                        name
                        unit
                        scaleMin
                        scaleMax
                        scaleMinLabel
                        scaleMaxLabel
                    }
                }
                b: variables {
                    id
                    variable {
                        id
                        name
                        unit
                        scaleMin
                        scaleMax
                        scaleMinLabel
                        scaleMaxLabel
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert len(response.json()["data"]["a"]) == len(VARIABLES.keys())
    assert len(response.json()["data"]["b"]) == len(VARIABLES.keys())


@pytest.mark.asyncio
async def test_graphql_reference_duplicates(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables(variables: ["main-sheet-load"]) {
                    id
                    a: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: starboard, sailset: ["full-main", "full-mizzen", "blade"]}) {
                        alarmLow
                        alarmHigh
                        target
                        warningHigh
                        warningLow
                    }
                    b: reference(case: {awaRange: upwind, awsRange: aws_20_25, tack: starboard, sailset: ["full-main", "full-mizzen", "blade"]}) {
                        alarmLow
                        alarmHigh
                        target
                        warningHigh
                        warningLow
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "variables": [
                {
                    "id": "main-sheet-load",
                    "a": {
                        "alarmLow": None,
                        "warningLow": None,
                        "target": 9.6,
                        "warningHigh": 13.5,
                        "alarmHigh": 15.0,
                    },
                    "b": {
                        "alarmLow": None,
                        "warningLow": None,
                        "target": 9.6,
                        "warningHigh": 13.5,
                        "alarmHigh": 15.0,
                    },
                },
            ]
        }
    }


@pytest.mark.asyncio
async def test_sail_system_actual(
    async_client: AsyncClient, mqtt_client_send: MqttClient
):
    await mqtt_client_send.publish(
        PrimaryWinchPs.TOPIC,
        """{
            "st_Load/i_Load": 420,
            "st_Load/x_Failure": false,
            "st_Load/x_MaxLimitReached": false,
            "st_Load/i_MaxLoadSetting": 500
        }""",
    )
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables(variables: ["primary-winch-ps-load"]) {
                    id
                    actual {
                        id
                        value
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "variables": [
                {
                    "id": "primary-winch-ps-load",
                    "actual": {
                        "id": "primary-winch-ps-load",
                        "value": 4.2,
                    },
                },
            ]
        }
    }


@pytest.mark.asyncio
async def test_alarms(async_client: AsyncClient, mqtt_client_send: MqttClient):
    await mqtt_client_send.publish(
        MainCheckstay.TOPIC,
        """{
            "st_position/i_Position_permille": 500,
            "st_position/i_Position_mm": 300,
            "st_position/i_MaxPosition": 550,
            "st_position/i_MinPosition": 50,
            "st_position/x_Failure": false,
            "st_position/x_MaxLimitReached": false,
            "st_position/x_MinLimitReached": false,
            "i_Load": 500,
            "st_Load/x_Failure": false,
            "st_Load/x_MaxLimitReached": true,
            "st_Load/i_MaxLoadSetting": 450,
            "st_LoadPs/i_Load": 420,
            "st_LoadPs/x_Failure": false,
            "st_LoadPs/i_MaxLoadSetting": 450,
            "st_LoadPs/x_MaxLimitReached": false,
            "st_LoadSb/i_Load": 500,
            "st_LoadSb/x_Failure": false,
            "st_LoadSb/i_MaxLoadSetting": 400,
            "st_LoadSb/x_MaxLimitReached": true
        }""",
    )
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                alarms(alarms: ["main-checkstay-deflector-load-alarm"]) {
                    id
                    name
                    unit
                    thresholdValue
                    actualValue
                    active
                    actual {
                        id
                        variable {
                            unit
                        }
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "alarms": [
                {
                    "id": "main-checkstay-deflector-load-alarm",
                    "name": "Main Deflector Load Alarm",
                    "unit": "tonne",
                    "active": True,
                    "thresholdValue": 4.5,
                    "actualValue": 5.0,
                    "actual": {
                        "id": "main-checkstay-deflector-load",
                        "variable": {
                            "unit": "tonne",
                        },
                    },
                },
            ]
        }
    }


@pytest.mark.asyncio
async def test_active_alarms(async_client: AsyncClient, mqtt_client_send: MqttClient):
    await mqtt_client_send.publish(
        MainCheckstay.TOPIC,
        """{
            "st_position/i_Position_permille": 500,
            "st_position/i_Position_mm": 300,
            "st_position/i_MaxPosition": 550,
            "st_position/i_MinPosition": 50,
            "st_position/x_Failure": false,
            "st_position/x_MaxLimitReached": false,
            "st_position/x_MinLimitReached": false,
            "i_Load": 500,
            "st_Load/x_Failure": false,
            "st_Load/x_MaxLimitReached": true,
            "st_Load/i_MaxLoadSetting": 450,
            "st_LoadPs/i_Load": 420,
            "st_LoadPs/x_Failure": false,
            "st_LoadPs/i_MaxLoadSetting": 450,
            "st_LoadPs/x_MaxLimitReached": false,
            "st_LoadSb/i_Load": 500,
            "st_LoadSb/x_Failure": false,
            "st_LoadSb/i_MaxLoadSetting": 400,
            "st_LoadSb/x_MaxLimitReached": true
        }""",
    )
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                alarms(active: true) {
                    id
                    thresholdValue
                    actualValue
                    active
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "alarms": [
                {
                    "id": "main-checkstay-deflector-load-alarm",
                    "active": True,
                    "thresholdValue": 4.5,
                    "actualValue": 5.0,
                },
                {
                    "id": "main-checkstay-sb-load-alarm",
                    "active": True,
                    "thresholdValue": 4.0,
                    "actualValue": 5.0,
                },
            ]
        }
    }


@pytest.mark.asyncio
async def test_at_sensors(async_client: AsyncClient, mqtt_client_send: MqttClient):
    await mqtt_client_send.publish(
        ApparentWindSpeed.TOPIC,
        json.dumps({"field": "app_wind_speed_kts", "value": 22.826641}),
    )
    await mqtt_client_send.publish(
        ApparentWindAngle.TOPIC,
        json.dumps({"field": "app_wind_angle", "value": 69.311159}),
    )
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables(variables: ["aws", "awa"]) {
                    id
                    actual {
                        id
                        value
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "variables": [
                {"id": "aws", "actual": {"id": "aws", "value": 22.826641}},
                {"id": "awa", "actual": {"id": "awa", "value": 69.311159}},
            ]
        }
    }


@pytest.mark.asyncio
async def test_fiber_optics_actual(
    async_client: AsyncClient, mqtt_client_send: MqttClient
):
    fo_payload = json.loads((Path(__file__).parent / "fo.json").read_text())
    await mqtt_client_send.publish(FiberOptic.TOPIC, json.dumps(fo_payload))
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                variables(
                    variables: ["fiber-optic-main-v1-ps", "fiber-optic-mizzen-forestay"]
                ) {
                    id
                    variable {
                        id
                        name
                        unit
                    }
                    actual {
                        id
                        value
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "variables": [
                {
                    "id": "fiber-optic-main-v1-ps",
                    "variable": {
                        "id": "fiber-optic-main-v1-ps",
                        "name": "V1 PT",
                        "unit": "tonne",
                    },
                    "actual": {
                        "id": "fiber-optic-main-v1-ps",
                        "value": fo_payload["mm-rigging-load-v1-port"],
                    },
                },
                {
                    "id": "fiber-optic-mizzen-forestay",
                    "variable": {
                        "id": "fiber-optic-mizzen-forestay",
                        "name": "Forestay",
                        "unit": "tonne",
                    },
                    "actual": {
                        "id": "fiber-optic-mizzen-forestay",
                        "value": fo_payload["mz-rigging-load-forestay"],
                    },
                },
            ]
        }
    }


@pytest.mark.asyncio
async def test_sails(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                sails {
                    id
                    abbreviation
                    positionId
                    name
                    variantName
                }
            }
            """
        },
    )

    assert response.status_code == 200
    sails = response.json()["data"]["sails"]
    assert len(sails) > 0


@pytest.mark.asyncio
async def test_sails_single(async_client: AsyncClient):
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                sails(sails: ["full-main"]) {
                    id
                    abbreviation
                    variantName
                    name
                    positionId
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "sails": [
                {
                    "id": "full-main",
                    "abbreviation": "FM",
                    "positionId": "main",
                    "name": "Full Main",
                    "variantName": "Full",
                }
            ]
        }
    }


@pytest.mark.asyncio
async def test_position_alarm_in_mm(
    async_client: AsyncClient, mqtt_client_send: MqttClient
):
    await mqtt_client_send.publish(
        MainCheckstay.TOPIC,
        """{
            "st_position/i_Position_permille": 1000,
            "st_position/i_Position_mm": 560,
            "st_position/i_MaxPosition": 550,
            "st_position/i_MinPosition": 50,
            "st_position/x_Failure": false,
            "st_position/x_MaxLimitReached": true,
            "st_position/x_MinLimitReached": false,
            "i_Load": 500,
            "st_Load/x_Failure": false,
            "st_Load/x_MaxLimitReached": false,
            "st_Load/i_MaxLoadSetting": 450,
            "st_LoadPs/i_Load": 420,
            "st_LoadPs/x_Failure": false,
            "st_LoadPs/i_MaxLoadSetting": 450,
            "st_LoadPs/x_MaxLimitReached": false,
            "st_LoadSb/i_Load": 300,
            "st_LoadSb/x_Failure": false,
            "st_LoadSb/i_MaxLoadSetting": 400,
            "st_LoadSb/x_MaxLimitReached": false
        }""",
    )
    await asyncio.sleep(0.1)
    response = await async_client.post(
        "/graphql",
        json={
            "query": """
            query {
                alarms(active: true) {
                    id
                    unit
                    thresholdValue
                    actualValue
                    actual {
                        id
                    }
                }
            }
            """
        },
    )

    assert response.status_code == 200
    assert response.json() == {
        "data": {
            "alarms": [
                {
                    "id": "main-checkstay-deflector-max-position-alarm",
                    "unit": "mm",
                    "thresholdValue": 550.0,
                    "actualValue": 560.0,
                    "actual": {"id": "main-checkstay-deflector-relative-position"},
                },
            ]
        }
    }
