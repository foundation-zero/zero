import pytest
from pydantic import ValidationError

from thrs.control.modules.drives.control import DrivesParameters


def test_the_default_parameters_are_valid():
    DrivesParameters()


@pytest.mark.parametrize("recovery_temperature", [35, 36])
def test_the_shorepower_recovery_temperature_must_be_below_its_maximum_supply(
    recovery_temperature: float,
):
    with pytest.raises(ValidationError, match="shore power recovery temperature"):
        DrivesParameters(
            shorepower_maximum_supply_temperature=35,
            shorepower_recovery_temperature=recovery_temperature,
        )


@pytest.mark.parametrize("recovery_temperature", [60, 61])
def test_the_propulsion_recovery_temperature_must_be_below_its_maximum_supply(
    recovery_temperature: float,
):
    with pytest.raises(ValidationError, match="propulsion recovery temperature"):
        DrivesParameters(
            propulsion_maximum_supply_temperature=60,
            propulsion_recovery_temperature=recovery_temperature,
        )


@pytest.mark.parametrize("drives_minimum", [0.3, 0.29])
def test_the_shorepower_minimum_pump_dutypoint_may_equal_or_exceed_the_drives_one(
    drives_minimum: float,
):
    DrivesParameters(
        shorepower_minimum_pump_dutypoint=0.3,
        drives_minimum_pump_dutypoint=drives_minimum,
    )


def test_the_shorepower_minimum_pump_dutypoint_must_not_be_below_the_drives_one():
    with pytest.raises(ValidationError, match="shore power minimum pump duty point"):
        DrivesParameters(
            shorepower_minimum_pump_dutypoint=0.3,
            drives_minimum_pump_dutypoint=0.31,
        )


@pytest.mark.parametrize(
    ("parameter", "value"),
    [
        ("shorepower_maximum_supply_temperature", 65.5),
        ("propulsion_maximum_supply_temperature", 65.5),
        ("shorepower_flow_setpoint", -1),
        ("shorepower_minimum_flow", -1),
        ("shorepower_minimum_pump_dutypoint", 0.05),
        ("shorepower_minimum_pump_dutypoint", 1.1),
        ("propulsion_drives_flow_setpoint", -1),
        ("flowcontrol_minimum_opening", -0.1),
        ("flowcontrol_minimum_opening", 1.1),
        ("cooldown_temperature_difference", 0),
    ],
)
def test_a_parameter_outside_its_bounds_is_rejected(parameter: str, value: float):
    with pytest.raises(ValidationError, match=parameter):
        DrivesParameters.model_validate({parameter: value})
