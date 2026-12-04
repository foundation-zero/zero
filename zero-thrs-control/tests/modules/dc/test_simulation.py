from datetime import UTC, datetime, timedelta

import pytest
from pytest import fixture

from tests.helpers.simulation_inputs import simulator_input_field_setters
from tests.modules.dc.conftest import DcSimulation
from thrs.control.modules.dc.control import DcControl
from thrs.control.modules.dc.io import (
    DcControlValues,
    DcSensorValues,
    DcSimulationInputs,
    DcSimulationOutputs,
)
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import dc_path


@fixture(params=list(simulator_input_field_setters(DcSimulationInputs)))
def incorrect_simulation_inputs(
    simulation_inputs: DcSimulationInputs, request: pytest.FixtureRequest
) -> DcSimulationInputs:
    request.param(simulation_inputs, -9e7)
    return simulation_inputs


def test_simulation_step(control: DcControl, simulation: DcSimulation):
    result = simulation.tick(control.initial()[0])

    assert isinstance(result.simulation_outputs, DcSimulationOutputs)


def test_dc_simulation_inputs(incorrect_simulation_inputs: DcSimulationInputs):
    with Fmu(dc_path) as fmu:
        simulation = Simulation(
            DcSensorValues,
            DcSimulationOutputs,
            fmu,
            incorrect_simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )

        with pytest.raises(Exception):
            for _i in range(300):
                simulation.tick(
                    DcControlValues.initial(),  # TODO: add actual control values
                )
