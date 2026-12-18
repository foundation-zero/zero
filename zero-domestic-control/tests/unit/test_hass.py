import asyncio
from contextlib import AbstractContextManager, nullcontext
from unittest.mock import Mock, call

import pytest
from pytest_mock import MockerFixture
from structlog.testing import capture_logs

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
    client.async_get_domains = mocker.AsyncMock(
        return_value={"input_number": domain, "script": domain}
    )
    return Hass(client), client, services


async def test_set_lighting_group_level_sets_the_helper(mocker: MockerFixture):
    hass, _, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=0.7)
    )

    assert services["set_value"].call_args == call(
        value=70, entity_id="input_number.owner_cabin_170_ambient"
    )
    assert not services["light_turn_on"].called
    assert not services["light_turn_off"].called


async def test_set_lighting_group_full_runs_the_turn_on_script(mocker: MockerFixture):
    hass, _, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=1.0)
    )

    assert services["light_turn_on"].call_args == call(
        dim_level="input_number.owner_cabin_170_ambient", min_level=100
    )
    assert not services["set_value"].called


async def test_set_lighting_group_off_runs_the_turn_off_script(mocker: MockerFixture):
    hass, _, services = _hass(mocker)

    await hass.set_lighting_group(
        LightingGroup(id="owners-cabin/ambient", room_id="owners-cabin", level=0.0)
    )

    assert services["light_turn_off"].call_args == call(
        dim_level="input_number.owner_cabin_170_ambient"
    )
    assert not services["set_value"].called


async def test_set_lighting_group_looks_the_services_up_once(mocker: MockerFixture):
    hass, client, _ = _hass(mocker)

    for level in (0.0, 0.5, 1.0):
        await hass.set_lighting_group(
            LightingGroup(id="owners-cabin/main", room_id="owners-cabin", level=level)
        )

    assert client.async_get_domains.call_count == 1


async def test_set_lighting_group_reads_the_services_again_when_one_was_missing(
    mocker: MockerFixture,
):
    hass, client, services = _hass(mocker)
    domains = client.async_get_domains.return_value
    starting = {"input_number": domains["input_number"]}
    client.async_get_domains.side_effect = [starting, domains]
    off = LightingGroup(id="owners-cabin/main", room_id="owners-cabin", level=0.0)

    with pytest.raises(LookupError, match=r"script\.light_turn_off"):
        await hass.set_lighting_group(off)
    await hass.set_lighting_group(off)

    assert client.async_get_domains.call_count == 2
    assert services["light_turn_off"].called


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


_HELPER = "input_number.owner_cabin_170_ambient"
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
    mocker: MockerFixture,
):
    events = [
        mocker.Mock(data=_change(_HELPER, None, _state(_HELPER, "40.0"))),
        mocker.Mock(data=_change(_HELPER, _state(_HELPER, "40.0"), None)),
        mocker.Mock(
            data=_change(_COVER, _state(_COVER, "open", 20), _state(_COVER, "open", 60))
        ),
    ]
    hass_ws = mocker.MagicMock()
    no_states: list[Mock] = []
    hass_ws.get_states.return_value = no_states
    hass_ws.listen_events.return_value.__enter__.return_value = events
    sink = mocker.Mock()
    failure = RuntimeError("broker down")
    sink.send = mocker.AsyncMock(side_effect=[None, failure])

    with capture_logs() as logs:
        await HassControl(hass_ws, sink).run()
        await asyncio.sleep(0.05)

    assert sink.send.call_args_list == [call(_GROUP), call(_BLIND)]
    assert {
        "event": "Publishing a Home Assistant change failed",
        "log_level": "error",
        "exc_info": failure,
    } in logs


async def test_control_publishes_the_current_states_then_the_changes(
    mocker: MockerFixture,
):
    def state(entity_id: str, value: str) -> Mock:
        return mocker.Mock(
            entity_id=entity_id,
            **{"model_dump.return_value": _state(entity_id, value)},
        )

    hass_ws = mocker.MagicMock()
    hass_ws.get_states.return_value = [
        state(_HELPER, "40.0"),
        state("input_number.zz_probe", "10.0"),
        state(_HELPER.replace("ambient", "main"), "-30.0"),
    ]
    main = _HELPER.replace("ambient", "main")
    hass_ws.listen_events.return_value.__enter__.return_value = [
        mocker.Mock(data=_change(main, _state(main, "-30.0"), _state(main, "50.0")))
    ]
    sink = mocker.Mock()
    sink.send = mocker.AsyncMock()

    await HassControl(hass_ws, sink).run()
    await asyncio.sleep(0.05)

    called = [name for name, *_ in hass_ws.mock_calls]
    assert called.index("listen_events") < called.index("get_states")
    assert sink.send.call_args_list == [
        call(_GROUP),
        call(LightingGroup(id="owners-cabin/main", room_id="owners-cabin", level=0.0)),
        call(LightingGroup(id="owners-cabin/main", room_id="owners-cabin", level=0.5)),
    ]


async def test_control_keeps_listening_when_reading_the_states_fails(
    mocker: MockerFixture,
):
    hass_ws = mocker.MagicMock()
    hass_ws.get_states.side_effect = RuntimeError("message too big")
    hass_ws.listen_events.return_value.__enter__.return_value = [
        mocker.Mock(
            data=_change(_HELPER, _state(_HELPER, "-40.0"), _state(_HELPER, "40.0"))
        )
    ]
    sink = mocker.Mock()
    sink.send = mocker.AsyncMock()

    with capture_logs() as logs:
        await HassControl(hass_ws, sink).run()
        await asyncio.sleep(0.05)

    assert sink.send.call_args_list == [call(_GROUP)]
    assert {
        "event": "Reading Home Assistant's current states failed",
        "log_level": "error",
        "exc_info": True,
    } in logs
