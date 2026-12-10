from collections import Counter

from loads.registry.registry import (
    _RIGGING_LOADS,
    SAIL_SYSTEM_MODELS,
    SENSOR_VARIABLES,
    _build_loads_model_variable_definitions,
    _build_sail_system_alarm_definitions,
)


def _duplicates(ids: list[str]) -> list[str]:
    return [item for item, count in Counter(ids).items() if count > 1]


def test_variable_ids_are_unique():
    variable_ids = [
        *(
            variable.id
            for model in SAIL_SYSTEM_MODELS
            for variable in _build_loads_model_variable_definitions(model)
        ),
        *(variable.id for variable in _RIGGING_LOADS),
    ]

    assert _duplicates(variable_ids) == []


def test_alarm_ids_are_unique():
    alarm_ids = [
        alarm.id
        for model in SAIL_SYSTEM_MODELS
        for alarm in _build_sail_system_alarm_definitions(
            model, list(SENSOR_VARIABLES.values())
        )
    ]

    assert _duplicates(alarm_ids) == []
