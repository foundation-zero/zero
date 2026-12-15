import pytest
from fmpy.fmi1 import FMICallException
from pydantic import ValidationError

from tests.helpers.simulation_inputs import simulator_input_field_setters
from tests.modules.drives.conftest import DrivesSimulation
from thrs.control.modules.drives.control import DrivesControl
from thrs.control.modules.drives.io import (
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.input_output.definitions.control import Valve


@pytest.fixture(params=list(simulator_input_field_setters(DrivesSimulationInputs)))
def incorrect_simulation_inputs(
    simulation_inputs_inactive: DrivesSimulationInputs, request: pytest.FixtureRequest
) -> DrivesSimulationInputs:
    request.param(simulation_inputs_inactive, -9e7)
    return simulation_inputs_inactive


def test_simulation_step(control: DrivesControl, simulation: DrivesSimulation):
    result = simulation.tick(control.initial()[0])

    assert isinstance(result.simulation_outputs, DrivesSimulationOutputs)


def test_drives_simulation_inputs(
    incorrect_simulation_inputs: DrivesSimulationInputs,
    simulation: DrivesSimulation,
    control: DrivesControl,
):
    simulation.update_simulation_inputs(incorrect_simulation_inputs)
    control_values, _ = control.initial()
    control_values.drives_pump1.on.value = True
    control_values.drives_pump1.dutypoint.value = 1
    for switch in (
        control_values.drives_switch_shorepower_supply,
        control_values.drives_switch_shorepower_return,
        control_values.drives_switch_propdrive_aft1,
        control_values.drives_switch_propdrive_aft2,
        control_values.drives_switch_propdrive_fwd1,
        control_values.drives_switch_propdrive_fwd2,
    ):
        switch.setpoint.value = Valve.OPEN
    control_values.drives_mix_recovery.setpoint.value = Valve.MIXING_A_TO_AB

    with pytest.raises((ValidationError, FMICallException)):
        for _i in range(300):
            simulation.tick(control_values)
