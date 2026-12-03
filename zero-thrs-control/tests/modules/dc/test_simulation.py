import pytest
from fmpy.fmi1 import FMICallException
from pydantic import ValidationError
from pytest import fixture

from tests.helpers.simulation_inputs import simulator_input_field_setters
from tests.modules.dc.conftest import CONVERTER_GROUPS, DcSimulation
from thrs.control.modules.dc.control import DcControl
from thrs.control.modules.dc.io import DcSimulationInputs, DcSimulationOutputs
from thrs.input_output.definitions.control import Valve


@fixture(params=list(simulator_input_field_setters(DcSimulationInputs)))
def incorrect_simulation_inputs(
    simulation_inputs: DcSimulationInputs, request: pytest.FixtureRequest
) -> DcSimulationInputs:
    request.param(simulation_inputs, -9e7)
    return simulation_inputs


def test_simulation_step(control: DcControl, simulation: DcSimulation):
    result = simulation.tick(control.initial()[0])

    assert isinstance(result.simulation_outputs, DcSimulationOutputs)


def test_dc_simulation_inputs(
    incorrect_simulation_inputs: DcSimulationInputs,
    simulation: DcSimulation,
    control: DcControl,
):
    control_values, _ = control.initial()
    for group in CONVERTER_GROUPS:
        pump = group.pump(control_values)
        pump.on.value = True
        pump.dutypoint.value = 1
        group.mix(control_values).setpoint.value = Valve.MIXING_A_TO_AB
        for branch in group.branches:
            group.switch(control_values, branch).setpoint.value = Valve.OPEN

    with pytest.raises((ValidationError, FMICallException)):
        for _i in range(300):
            simulation.tick(control_values)
