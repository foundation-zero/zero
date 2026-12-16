import importlib
import pkgutil
from typing import Any

import pytest

import thrs.control.modules
from tests.modules.thrusters.conftest import ThrustersSimulation
from thrs.control.controller_set import ControllerSet
from thrs.control.controllers import (
    FlowBalanceController,
    FlowPumpController,
    LinkedPidController,
)
from thrs.control.declarations import PidLinks
from thrs.control.modules.consumers.control import (
    ConsumersControl,
    ConsumersControllers,
)
from thrs.control.modules.thrusters.control import (
    ThrustersControl,
    ThrustersControlMode,
    ThrustersParameters,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
)
from thrs.input_output.base import Stamped


def test_a_set_builds_each_declaration_into_its_running_controller(
    thrusters_control: ThrustersControl,
):
    assert isinstance(
        thrusters_control.thrusters_heat_dump_controller, LinkedPidController
    )
    assert isinstance(
        thrusters_control.thrusters_aft_flow_controller, LinkedPidController
    )
    assert isinstance(thrusters_control.thrusters_pump_controller, FlowPumpController)
    assert isinstance(thrusters_control.thrusters_flow_balance, FlowBalanceController)
    assert isinstance(ThrustersControl.thrusters_heat_dump_controller, PidLinks)


def test_a_set_builds_its_own_controllers_for_each_control(
    thrusters_control: ThrustersControl, simulation: ThrustersSimulation
):
    other = ThrustersControl(parameters=ThrustersParameters(), time_fn=simulation.time)

    assert (
        thrusters_control.thrusters_aft_flow_controller
        is not other.thrusters_aft_flow_controller
    )


def test_a_set_connects_a_controller_to_the_branch_it_feeds(
    thrusters_control: ThrustersControl,
):
    controller = thrusters_control.thrusters_aft_recovery_temperature_controller
    sensor_values = ThrustersSensorValues.initial()
    sensor_values.thrusters_temperature_aft.temperature = Stamped.stamp(40.0)

    controller.enable()
    controller.step(sensor_values)

    output = controller.values().output.value
    assert output is not None
    assert thrusters_control.thrusters_aft_flow_controller.setpoint == output


def test_a_set_connects_a_flow_balance_to_its_branches(
    thrusters_control: ThrustersControl,
):
    thrusters_control.thrusters_flow_balance.set_setpoint(20.0)

    assert thrusters_control.thrusters_aft_flow_controller.setpoint == 20.0
    assert thrusters_control.thrusters_fwd_flow_controller.setpoint == 20.0


def test_a_set_refuses_a_controller_declared_outside_it():
    with pytest.raises(TypeError, match="not declared before it"):

        class _Incomplete(
            ControllerSet[
                ThrustersSensorValues,
                ThrustersControlValues,
                ThrustersParameters,
                ThrustersControlMode,
            ]
        ):
            aft_recovery_temperature = (
                ThrustersControl.thrusters_aft_recovery_temperature_controller
            )


def test_a_flow_distribution_needs_exactly_one_branch_taking_the_rest():
    with pytest.raises(ValueError, match="Exactly one branch"):
        ConsumersControllers.flow_distribution(
            branches=[
                ConsumersControl.consumers_bypass_flow_controller,
                ConsumersControl.consumers_bypass_flow_controller,
            ]
        )


def _sets() -> list[type[ControllerSet[Any, Any, Any, Any]]]:
    for module in pkgutil.walk_packages(
        thrs.control.modules.__path__, f"{thrs.control.modules.__name__}."
    ):
        importlib.import_module(module.name)
    # Each module's controllers subclass ControllerSet; its control subclasses those.
    return [
        cls
        for controllers in ControllerSet.__subclasses__()
        if controllers.__module__.startswith(thrs.control.modules.__name__)
        for cls in controllers.__subclasses__()
    ]


@pytest.mark.parametrize("controller_set", _sets(), ids=lambda cls: cls.__name__)
def test_each_controller_of_a_set_has_its_controller_state_field(
    controller_set: type[ControllerSet[Any, Any, Any, Any]],
):
    module = importlib.import_module(controller_set.__module__)
    state = getattr(
        module, controller_set.__name__.removesuffix("Control") + "ControllerState"
    )
    declared = {
        name: value.links
        for name, value in vars(controller_set).items()
        if hasattr(value, "values_field")
    }

    published = {
        name: state.model_fields[name].json_schema_extra["links"]
        for name in declared
        if name in state.model_fields
    }
    assert published == declared
