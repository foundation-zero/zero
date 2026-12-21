import pytest
from pydantic import ValidationError

from thrs.control.modules.thrusters.control import (
    SUPPLY_TEMPERATURE_ALARM,
    ThrustersParameters,
)


def test_the_default_parameters_are_valid():
    ThrustersParameters()


def test_the_overheat_supply_temperature_must_not_exceed_the_supply_temperature_alarm():
    with pytest.raises(ValidationError, match="overheat_supply_temperature"):
        ThrustersParameters(overheat_supply_temperature=SUPPLY_TEMPERATURE_ALARM + 0.5)


def test_an_overheat_supply_temperature_at_the_supply_temperature_alarm_is_valid():
    ThrustersParameters(overheat_supply_temperature=SUPPLY_TEMPERATURE_ALARM)


@pytest.mark.parametrize("overheat_supply_temperature", [74, 75])
def test_the_overheat_supply_temperature_must_be_above_the_maximum_supply_temperature(
    overheat_supply_temperature: float,
):
    with pytest.raises(ValidationError, match="Overheat supply temperature"):
        ThrustersParameters(
            maximum_supply_temperature=75,
            overheat_supply_temperature=overheat_supply_temperature,
        )
