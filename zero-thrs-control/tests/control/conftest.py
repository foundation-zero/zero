from datetime import UTC, datetime, timedelta
from typing import Protocol
from unittest.mock import Mock

import pytest

from tests.modules.thrusters.conftest import ThrustersSimulation
from tests.orchestration.simples import (
    SimpleControl,
    SimpleControllerState,
    SimpleInOut,
    SimpleMode,
    SimpleParameters,
    simple_control_values,
)
from thrs.control.modules.thrusters.control import ThrustersControl
from thrs.control.modules.thrusters.io import (
    ThrustersSensorValues,
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
)
from thrs.control.modules.thrusters.state import ThrustersParameters
from thrs.control.switching import Switching
from thrs.orchestration.simulation import Simulation
from thrs.runtime.descriptions.simulation import THRUSTERS_SIMULATION_INPUTS
from thrs.simulation.fmu import Fmu

type SimpleSwitching = Switching[
    SimpleInOut, SimpleInOut, SimpleParameters, SimpleMode, SimpleControllerState
]


class MakeSwitching(Protocol):
    def __call__(self, manual_flow: float = 1.0) -> SimpleSwitching: ...


@pytest.fixture
def simulation_inputs():
    return THRUSTERS_SIMULATION_INPUTS


@pytest.fixture
def simulation(
    thrusters_fmu: Fmu,
    simulation_inputs: ThrustersSimulationInputs,
) -> ThrustersSimulation:
    return Simulation(
        ThrustersSensorValues,
        ThrustersSimulationOutputs,
        thrusters_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )


@pytest.fixture
def thrusters_control(
    simulation: ThrustersSimulation, postgres_db: Mock
) -> ThrustersControl:
    return ThrustersControl(parameters=ThrustersParameters(), time_fn=simulation.time)


@pytest.fixture
def switching() -> MakeSwitching:
    def _make(manual_flow: float = 1.0) -> SimpleSwitching:
        switching = Switching(
            lambda parameters, _: SimpleControl(parameters, datetime.now),
            SimpleParameters.initial(),
            name="simple",
        )
        switching.update_manual_controls(simple_control_values(flow=manual_flow))
        return switching

    return _make
