from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from pytest import fixture

from tests.helpers.simulation_inputs import simulator_input_field_setters
from thrs.control.modules.drives.io import (
    DrivesSensorValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import drives_path


@fixture(
    params=list(
        simulator_input_field_setters(
            DrivesSimulationInputs,
            ignore=[
                # The FMU tolerates this, even with the control running
                ("drives_dhw_supply", "flow"),
            ],
        )
    )
)
def incorrect_simulation_inputs(simulation_inputs_inactive, request):
    request.param(simulation_inputs_inactive, -9e7)
    return simulation_inputs_inactive


def test_simulation_step(control, simulation):
    result = simulation.tick(control.initial()[0])

    assert isinstance(result.simulation_outputs, DrivesSimulationOutputs)


def test_drives_simulation_inputs(incorrect_simulation_inputs, control):
    with Fmu(drives_path) as fmu:
        simulation = Simulation(
            DrivesSensorValues,
            DrivesSimulationOutputs,
            fmu,
            incorrect_simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )

        # The FMU runs away to temperatures below absolute zero.
        with pytest.raises(ValidationError, match=r"greater than or equal to -273\.15"):
            for _i in range(300):
                simulation.tick(control.initial()[0])
