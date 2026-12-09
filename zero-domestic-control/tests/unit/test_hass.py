from contextlib import AbstractContextManager, nullcontext
from unittest.mock import Mock, call

import pytest
from pytest_mock import MockerFixture

from domestic_control.messages import LightingGroup
from domestic_control.services.hass import (
    Hass,
    helper_value_to_level,
    level_to_helper_value,
)


@pytest.mark.parametrize(
    ("level", "expected"), [(0.5, 50), (0.999, 100), (0.333, 33), (0.004, 1)]
)
def test_level_to_helper_value(level: float, expected: int):
    assert level_to_helper_value(level) == expected


@pytest.mark.parametrize(
    ("value", "expected"), [(50.0, 0.5), (100.0, 1.0), (0.0, 0.0), (-50.0, 0.0)]
)
def test_helper_value_to_level(value: float, expected: float):
    assert helper_value_to_level(value) == expected


def _hass(mocker: MockerFixture):
    services = {
        "set_value": mocker.AsyncMock(),
        "light_turn_on": mocker.AsyncMock(),
        "light_turn_off": mocker.AsyncMock(),
    }

    def get_service(service_id: str) -> Mock:
        return mocker.Mock(async_trigger=services[service_id])

    domain = mocker.Mock()
    domain.get_service.side_effect = get_service
    client = mocker.Mock()
    client.async_get_domain = mocker.AsyncMock(return_value=domain)
    return Hass(client), client, services


async def test_set_lighting_group_level_sets_the_helper(mocker: MockerFixture):
    hass, client, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=0.7)
    )

    assert client.async_get_domain.call_args == call("input_number")
    assert services["set_value"].call_args == call(
        value=70, entity_id="input_number.owners_cabin_ambient"
    )
    assert not services["light_turn_on"].called
    assert not services["light_turn_off"].called


async def test_set_lighting_group_full_runs_the_turn_on_script(mocker: MockerFixture):
    hass, client, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=1.0)
    )

    assert client.async_get_domain.call_args == call("script")
    assert services["light_turn_on"].call_args == call(
        dim_level="input_number.owners_cabin_ambient", min_level=100
    )
    assert not services["set_value"].called


async def test_set_lighting_group_off_runs_the_turn_off_script(mocker: MockerFixture):
    hass, client, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=0.0)
    )

    assert client.async_get_domain.call_args == call("script")
    assert services["light_turn_off"].call_args == call(
        dim_level="input_number.owners_cabin_ambient"
    )
    assert not services["set_value"].called


@pytest.mark.parametrize(
    ("level", "expectation"),
    [
        (0.0, nullcontext()),
        (0.5, nullcontext()),
        (1.0, nullcontext()),
        (-0.3, pytest.raises(ValueError, match="not between 0 and 1")),
        (1.5, pytest.raises(ValueError, match="not between 0 and 1")),
    ],
)
def test_validate_level(
    mocker: MockerFixture, level: float, expectation: AbstractContextManager[object]
):
    hass, _, _ = _hass(mocker)

    with expectation:
        hass.validate_level(level)
