import pytest

from thrs.control.modules.drives.io import DrivesSensorValues
from thrs.control.modules.thrusters.control import (
    ThrustersControlMode,
    ThrustersParameters,
)
from thrs.input_output.links import link_candidates, link_path


def test_link_path_gives_the_path_of_the_field_a_link_reads():
    def link(values: DrivesSensorValues) -> object:
        return values.drives_temperature_supply.temperature

    assert link_path(link) == "drives_temperature_supply.temperature"


def test_link_path_refuses_a_link_that_reads_no_field():
    def not_a_field(_values: DrivesSensorValues) -> object:
        return 1.0

    with pytest.raises(TypeError, match="Not a field"):
        link_path(not_a_field)


def test_link_candidates_lists_both_sides_of_a_question_about_the_mode():
    def target(parameters: ThrustersParameters, mode: ThrustersControlMode) -> float:
        return (
            parameters.maximum_supply_temperature
            if mode.is_warmup or mode.is_recovery
            else parameters.cooling_temperature
        )

    assert link_candidates(target) == [
        "maximum_supply_temperature",
        "cooling_temperature",
    ]


def test_link_candidates_finds_every_parameter_of_a_chain():
    def target(parameters: ThrustersParameters, mode: ThrustersControlMode) -> float:
        if mode.is_idle:
            return parameters.cooling_temperature
        if mode.is_warmup and not mode.is_recovery:
            return parameters.warmup_temperature
        return parameters.recovery_temperature

    assert sorted(link_candidates(target)) == [
        "cooling_temperature",
        "recovery_temperature",
        "warmup_temperature",
    ]


def test_link_candidates_refuses_a_target_that_is_not_a_parameter():
    def target(parameters: ThrustersParameters, mode: ThrustersControlMode) -> float:
        return parameters.cooling_temperature + 1 if mode.is_idle else 0

    with pytest.raises(TypeError):
        link_candidates(target)
