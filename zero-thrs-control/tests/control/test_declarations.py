import pytest

from thrs.control.declarations import BranchLinks
from thrs.control.modules.thrusters.control import (
    ThrustersControllers,
    ThrustersParameters,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
)


def test_pid_refuses_to_feed_a_branch_that_follows_a_target_parameter():
    branch = ThrustersControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.thrusters_flowcontrol_aft.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.thrusters_flow_aft.flow,
        target=[lambda parameters: parameters.thrusters_minimum_flow],
        tuning=lambda parameters: parameters.aft_flow_balance_tuning,
    )

    with pytest.raises(ValueError, match="follows a target Parameter"):
        ThrustersControllers.pid(
            measurement=lambda sensor_values: (
                sensor_values.thrusters_temperature_aft.temperature
            ),
            actuator=branch,
            target=lambda parameters: parameters.recovery_temperature,
            tuning=lambda parameters: parameters.aft_temperature_tuning,
            output_limits=(
                lambda parameters: parameters.thrusters_minimum_flow,
                lambda parameters: parameters.thrusters_maximum_flow,
            ),
        )


def _flow_branch() -> BranchLinks[
    ThrustersSensorValues, ThrustersControlValues, ThrustersParameters
]:
    return ThrustersControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.thrusters_flowcontrol_aft.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.thrusters_flow_aft.flow,
        target=[
            lambda parameters: parameters.thrusters_minimum_flow,
            lambda parameters: parameters.cooling_flow,
        ],
        tuning=lambda parameters: parameters.aft_flow_balance_tuning,
    )


def _distribution_branch() -> BranchLinks[
    ThrustersSensorValues, ThrustersControlValues, ThrustersParameters
]:
    return ThrustersControllers.distribution_branch(
        actuator=lambda control_values: (
            control_values.thrusters_flowcontrol_fwd.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.thrusters_flow_fwd.flow,
        ratio=None,
        tuning=lambda parameters: parameters.fwd_flow_balance_tuning,
    )


def test_pid_refuses_to_feed_a_branch_that_takes_a_share_of_a_distribution():
    with pytest.raises(ValueError, match="takes a share of a distribution"):
        ThrustersControllers.pid(
            measurement=lambda sensor_values: (
                sensor_values.thrusters_temperature_fwd.temperature
            ),
            actuator=_distribution_branch(),
            target=lambda parameters: parameters.recovery_temperature,
            tuning=lambda parameters: parameters.fwd_temperature_tuning,
        )


def test_a_flow_balance_refuses_a_branch_that_takes_a_share():
    with pytest.raises(ValueError, match="cannot take a share"):
        ThrustersControllers.flow_balance(
            branches=[_flow_branch(), _distribution_branch()]
        )


def test_a_distribution_refuses_a_branch_that_takes_no_share():
    with pytest.raises(ValueError, match="must take a share"):
        ThrustersControllers.flow_distribution(
            branches=[_flow_branch(), _distribution_branch()]
        )


def test_a_distribution_has_exactly_one_branch_that_takes_the_rest():
    with pytest.raises(ValueError, match="Exactly one branch"):
        ThrustersControllers.flow_distribution(
            branches=[_distribution_branch(), _distribution_branch()]
        )
