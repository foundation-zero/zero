import asyncio
from contextlib import AbstractContextManager, nullcontext
from unittest.mock import Mock, call

import pytest
from pytest_mock import MockerFixture

from domestic_control.messages import Blind, LightingGroup
from domestic_control.services.hass import (
    Hass,
    HassControl,
    helper_value_to_level,
    level_to_helper_value,
    message_for,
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


def _state(
    entity_id: str, state: str, position: float | None = None
) -> dict[str, object]:
    return {
        "entity_id": entity_id,
        "state": state,
        "attributes": {} if position is None else {"current_position": position},
        "last_changed": "2026-12-09T10:00:00+00:00",
        "last_reported": "2026-12-09T10:00:00+00:00",
        "last_updated": "2026-12-09T10:00:00+00:00",
    }


def _change(
    entity_id: str, old: dict[str, object] | None, new: dict[str, object] | None
) -> dict[str, object]:
    return {"entity_id": entity_id, "old_state": old, "new_state": new}


_HELPER = "input_number.owners_cabin_ambient"
_COVER = "cover.owners_cabin_main_shear"


_GROUP = LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=0.4)
_BLIND = Blind(id="owners-cabin/main/shear", room_id="owners-cabin", level=0.6)


@pytest.mark.parametrize(
    ("event_data", "expected"),
    [
        (_change(_HELPER, _state(_HELPER, "-40.0"), _state(_HELPER, "40.0")), _GROUP),
        (_change(_HELPER, None, _state(_HELPER, "40.0")), _GROUP),
        (
            _change(_HELPER, _state(_HELPER, "unavailable"), _state(_HELPER, "40.0")),
            _GROUP,
        ),
        (_change(_HELPER, _state(_HELPER, "-40.0"), _state(_HELPER, "-60.0")), None),
        (_change(_HELPER, _state(_HELPER, "40.0"), None), None),
        (
            _change(_HELPER, _state(_HELPER, "40.0"), _state(_HELPER, "unavailable")),
            None,
        ),
        (
            _change(_COVER, _state(_COVER, "open", 20), _state(_COVER, "open", 60)),
            _BLIND,
        ),
        (
            _change(_COVER, _state(_COVER, "unavailable"), _state(_COVER, "open", 60)),
            _BLIND,
        ),
        (
            _change(_COVER, _state(_COVER, "open", 20.0), _state(_COVER, "open", 60.0)),
            _BLIND,
        ),
        (_change(_COVER, _state(_COVER, "open", 60), _state(_COVER, "open", 60)), None),
        (
            _change(_COVER, _state(_COVER, "open", 20), _state(_COVER, "unavailable")),
            None,
        ),
        (
            _change(
                "input_number.zz_probe",
                _state("input_number.zz_probe", "10.0"),
                _state("input_number.zz_probe", "40.0"),
            ),
            None,
        ),
        (
            _change(
                "cover.zz_probe",
                _state("cover.zz_probe", "open", 20),
                _state("cover.zz_probe", "open", 60),
            ),
            None,
        ),
        (_change(_HELPER, _state(_HELPER, "10.0"), _state(_HELPER, "250")), None),
        (_change(_HELPER, _state(_HELPER, "10.0"), _state(_HELPER, "nan")), None),
        (_change(_HELPER, _state(_HELPER, "10.0"), _state(_HELPER, "inf")), None),
        (
            _change(
                _COVER, _state(_COVER, "open", 20), _state(_COVER, "unavailable", 60)
            ),
            None,
        ),
        (_change(_COVER, _state(_COVER, "open", 20), _state(_COVER, "open", -5)), None),
        (_change("light.owner_cabin", None, None), None),
        ("not a dict", None),
    ],
)
def test_message_for_publishes_only_a_changed_value_of_our_entities(
    event_data: object, expected: LightingGroup | Blind | None
):
    assert message_for(event_data) == expected


async def test_control_sends_on_the_loop_and_logs_a_failed_send(
    mocker: MockerFixture, caplog: pytest.LogCaptureFixture
):
    events = [
        mocker.Mock(data=_change(_HELPER, None, _state(_HELPER, "40.0"))),
        mocker.Mock(data=_change(_HELPER, _state(_HELPER, "40.0"), None)),
        mocker.Mock(
            data=_change(_COVER, _state(_COVER, "open", 20), _state(_COVER, "open", 60))
        ),
    ]
    hass_ws = mocker.MagicMock()
    hass_ws.listen_events.return_value.__enter__.return_value = events
    sink = mocker.Mock()
    sink.send = mocker.AsyncMock(side_effect=[None, RuntimeError("broker down")])

    await HassControl(hass_ws, sink).run()
    await asyncio.sleep(0.05)

    assert sink.send.call_args_list == [call(_GROUP), call(_BLIND)]
    assert "publishing a Home Assistant change failed" in caplog.text
