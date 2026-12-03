from datetime import UTC, datetime, timedelta

import pytest
from fmpy.fmi1 import FMICallException
from pydantic import ValidationError
from pytest import fixture

from tests.helpers.collector import PolarsCollector
from tests.helpers.simulation_inputs import simulator_input_field_setters
from tests.helpers.simulation_runner import SimulationTestRunner
from tests.modules.dhw.conftest import DhwSimulation
from thrs.control.modules.dhw.control import DhwAlarms, DhwControl
from thrs.control.modules.dhw.io import (
    DhwControlValues,
    DhwSensorValues,
    DhwSimulationInputs,
    DhwSimulationOutputs,
)
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import dhw_path


def test_simulation(
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
    control: DhwControl,
    alarms: DhwAlarms,
):
    runner = SimulationTestRunner(simulation, simulation_inputs, control, alarms)

    collector = PolarsCollector()

    runner.run(20, collector)

    result = collector.result()
    assert result is not None
    assert result["time"].len() == 20


@fixture(
    params=list(
        simulator_input_field_setters(
            DhwSimulationInputs,
            ignore=[
                # The FMU tolerates these, even with the control running
                ("dhw_hvac_exchanger", "maximum_temperature"),
                ("dhw_seawater_supply", "temperature"),
                ("dhw_hotwater_demand", "flow"),
            ],
        )
    )
)
def incorrect_simulation_inputs(
    simulation_inputs: DhwSimulationInputs, request: pytest.FixtureRequest
) -> DhwSimulationInputs:
    request.param(simulation_inputs, -9e7)
    return simulation_inputs


def test_simulation_step(control: DhwControl, simulation: DhwSimulation):
    result = simulation.tick(control.initial()[0])

    assert isinstance(result.simulation_outputs, DhwSimulationOutputs)


def test_dhw_simulation_inputs(incorrect_simulation_inputs: DhwSimulationInputs):
    with Fmu(dhw_path) as fmu:
        simulation = Simulation(
            DhwSensorValues,
            DhwSimulationOutputs,
            fmu,
            incorrect_simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )

        with pytest.raises((ValidationError, FMICallException)):
            for _i in range(300):
                simulation.tick(
                    DhwControlValues.initial(),
                )
