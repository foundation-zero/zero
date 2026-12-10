from datetime import UTC, datetime, timedelta

import pytest

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.pvt.control import PvtAlarms, PvtControl
from thrs.control.modules.pvt.io import (
    PvtControlValues,
    PvtSensorValues,
    PvtSimulationInputs,
    PvtSimulationOutputs,
)
from thrs.control.modules.pvt.state import (
    PvtControllerState,
    PvtControlMode,
    PvtParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    Boundary,
    HeatSource,
    TemperatureBoundary,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu

type PvtSimulation = Simulation[
    PvtSensorValues,
    PvtControlValues,
    PvtSimulationInputs,
    PvtSimulationOutputs,
]

type PvtRunner = SimulationTestRunner[
    PvtSensorValues,
    PvtControlValues,
    PvtSimulationInputs,
    PvtSimulationOutputs,
    PvtParameters,
    PvtControlMode,
    PvtControllerState,
]


@pytest.fixture
def simulation_inputs() -> PvtSimulationInputs:
    return PvtSimulationInputs(
        pvt_main_fwd=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_main_aft=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_owners=HeatSource(heat_flow=Stamped.stamp(8000)),
        pvt_pcm_supply=TemperatureBoundary(temperature=Stamped.stamp(50)),
        pvt_seawater_supply=Boundary(
            temperature=Stamped.stamp(32), flow=Stamped.stamp(64)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@pytest.fixture
def control(simulation: PvtSimulation) -> PvtControl:
    return PvtControl(PvtParameters(), simulation.time)


@pytest.fixture
def simulation(pvt_fmu: Fmu, simulation_inputs: PvtSimulationInputs) -> PvtSimulation:
    return Simulation(
        PvtSensorValues,
        PvtSimulationOutputs,
        pvt_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )


@pytest.fixture
def alarms(simulation: PvtSimulation) -> PvtAlarms:
    return PvtAlarms(simulation.time)


@pytest.fixture
def runner(
    control: PvtControl,
    simulation: PvtSimulation,
    simulation_inputs: PvtSimulationInputs,
    alarms: PvtAlarms,
) -> PvtRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)
