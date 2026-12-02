from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Protocol
from unittest.mock import Mock

from pytest import fixture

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
from thrs.simulation.models.fmu_paths import thrusters_path

type SimpleSwitching = Switching[
    SimpleInOut, SimpleInOut, SimpleParameters, SimpleMode, SimpleControllerState
]


class MakeSwitching(Protocol):
    def __call__(self, manual_flow: float = 1.0) -> SimpleSwitching: ...


@fixture
def simulation_inputs():
    return THRUSTERS_SIMULATION_INPUTS


@fixture
def simulation(
    simulation_inputs: ThrustersSimulationInputs,
) -> Generator[ThrustersSimulation]:
    with Fmu(thrusters_path) as fmu:
        yield Simulation(
            ThrustersSensorValues,
            ThrustersSimulationOutputs,
            fmu,
            simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )


@fixture
def thrusters_control(
    simulation: ThrustersSimulation, postgres_db: Mock
) -> ThrustersControl:
    return ThrustersControl(parameters=ThrustersParameters(), time_fn=simulation.time)


@fixture
def switching() -> MakeSwitching:
    def _make(manual_flow: float = 1.0) -> SimpleSwitching:
        switching = Switching(
            lambda parameters: SimpleControl(parameters, datetime.now),
            SimpleParameters.initial(),
            name="simple",
        )
        switching.update_manual_controls(simple_control_values(flow=manual_flow))
        return switching

    return _make
