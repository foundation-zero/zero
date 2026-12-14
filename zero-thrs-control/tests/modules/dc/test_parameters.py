import pytest
from pydantic import ValidationError

from thrs.control.modules.dc.control import DcParameters


def test_the_default_parameters_are_valid():
    DcParameters()


def test_the_maximum_supply_temperature_must_not_exceed_the_converter_limit_of_65_c():
    with pytest.raises(ValidationError, match="maximum_supply_temperature"):
        DcParameters(maximum_supply_temperature=65.5)


def test_the_warmup_temperature_must_be_at_least_1_k_below_the_recovery_temperature():
    with pytest.raises(ValidationError, match="below the recovery temperature"):
        DcParameters(recovery_temperature=50, warmup_temperature=49.5)


def test_a_warmup_temperature_1_k_below_the_recovery_temperature_is_valid():
    DcParameters(recovery_temperature=50, warmup_temperature=49)


@pytest.mark.parametrize("recovery_temperature", [63, 64])
def test_the_recovery_temperature_must_be_below_the_maximum_supply_temperature(
    recovery_temperature: float,
):
    with pytest.raises(ValidationError, match="below the maximum supply temperature"):
        DcParameters(
            maximum_supply_temperature=63, recovery_temperature=recovery_temperature
        )


def test_the_converter_run_on_must_not_be_negative():
    with pytest.raises(ValidationError, match="converter_run_on"):
        DcParameters(converter_run_on=-1)


def test_a_zero_converter_run_on_is_valid():
    DcParameters(converter_run_on=0)
