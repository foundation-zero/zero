from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.thrusters.control import ThrustersAlarms, ThrustersControl
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
)
from thrs.control.modules.thrusters.state import (
    ThrustersControllerState,
    ThrustersControlMode,
    ThrustersParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    Boundary,
    Pcs,
    TemperatureBoundary,
    Thruster,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.definitions.units import PcsMode
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu

type ThrustersSimulation = Simulation[
    ThrustersSensorValues,
    ThrustersControlValues,
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
]

type ThrustersRunner = SimulationTestRunner[
    ThrustersSensorValues,
    ThrustersControlValues,
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
    ThrustersParameters,
    ThrustersControlMode,
    ThrustersControllerState,
]


@pytest.fixture
def simulation_inputs() -> ThrustersSimulationInputs:
    return ThrustersSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(4300)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(32), flow=Stamped.stamp(64)
        ),
        thrusters_pcm_supply=TemperatureBoundary(temperature=Stamped.stamp(50)),
        thrusters_pcs_aft=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        thrusters_pcs_fwd=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@pytest.fixture
def control(simulation: ThrustersSimulation, postgres_db: Mock) -> ThrustersControl:
    return ThrustersControl(ThrustersParameters(), simulation.time)


@pytest.fixture
def simulation(
    thrusters_fmu: Fmu, simulation_inputs: ThrustersSimulationInputs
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
def alarms(simulation: ThrustersSimulation) -> ThrustersAlarms:
    return ThrustersAlarms(simulation.time)


@pytest.fixture
def runner(
    control: ThrustersControl,
    simulation: ThrustersSimulation,
    simulation_inputs: ThrustersSimulationInputs,
    alarms: ThrustersAlarms,
) -> ThrustersRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)
