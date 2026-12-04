from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError
from pytest import fixture

from tests.helpers.simulation_inputs import simulator_input_field_setters
from thrs.control.modules.adsorption.control import AdsorptionControl
from thrs.control.modules.adsorption.io import (
    AdsorptionSensorValues,
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
)
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import adsorption_path


@fixture(
    params=list(simulator_input_field_setters(AdsorptionSimulationInputs, ignore=[]))
)
def incorrect_simulation_inputs(
    simulation_inputs: AdsorptionSimulationInputs, request: pytest.FixtureRequest
) -> AdsorptionSimulationInputs:
    request.param(simulation_inputs, -9e7)
    return simulation_inputs


def test_adsorption_simulation_inputs(
    incorrect_simulation_inputs: AdsorptionSimulationInputs, control: AdsorptionControl
):
    with Fmu(adsorption_path) as fmu:
        simulation = Simulation(
            AdsorptionSensorValues,
            AdsorptionSimulationOutputs,
            fmu,
            incorrect_simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )

        # The FMU runs away to temperatures below absolute zero.
        with pytest.raises(ValidationError, match=r"greater than or equal to -273\.15"):
            for _i in range(100):
                simulation.tick(control.initial()[0])
