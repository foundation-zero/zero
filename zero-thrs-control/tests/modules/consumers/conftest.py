from datetime import UTC, datetime, timedelta

import pytest

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.consumers.control import ConsumersAlarms, ConsumersControl
from thrs.control.modules.consumers.io import (
    ConsumersControlValues,
    ConsumersSensorValues,
    ConsumersSimulationInputs,
    ConsumersSimulationOutputs,
)
from thrs.control.modules.consumers.state import (
    ConsumersControllerState,
    ConsumersControlMode,
    ConsumersParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import Boundary
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu

type ConsumersSimulation = Simulation[
    ConsumersSensorValues,
    ConsumersControlValues,
    ConsumersSimulationInputs,
    ConsumersSimulationOutputs,
]

type ConsumersRunner = SimulationTestRunner[
    ConsumersSensorValues,
    ConsumersControlValues,
    ConsumersSimulationInputs,
    ConsumersSimulationOutputs,
    ConsumersParameters,
    ConsumersControlMode,
    ConsumersControllerState,
]


@pytest.fixture
def parameters() -> ConsumersParameters:
    return ConsumersParameters(
        dhw_enabled=True,
        dhw_flow_ratio_setpoint=0.33,
        adsorption_enabled=True,
        adsorption_flow_ratio_setpoint=0.33,
    )


@pytest.fixture
def control(
    parameters: ConsumersParameters, simulation: ConsumersSimulation
) -> ConsumersControl:
    return ConsumersControl(parameters, simulation.time)


@pytest.fixture
def simulation_inputs() -> ConsumersSimulationInputs:
    return ConsumersSimulationInputs(
        consumers_adsorption_supply=Boundary(
            temperature=Stamped.stamp(60),
            flow=Stamped.stamp(42),
        ),
        consumers_pcm_supply=Boundary(
            temperature=Stamped.stamp(60), flow=Stamped.stamp(94)
        ),
        consumers_dhw_supply=Boundary(
            temperature=Stamped.stamp(40),
            flow=Stamped.stamp(29),
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@pytest.fixture
def simulation(
    consumers_fmu: Fmu, simulation_inputs: ConsumersSimulationInputs
) -> ConsumersSimulation:
    return Simulation(
        ConsumersSensorValues,
        ConsumersSimulationOutputs,
        consumers_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )


@pytest.fixture
def alarms(simulation: ConsumersSimulation) -> ConsumersAlarms:
    return ConsumersAlarms(simulation.time)


@pytest.fixture
def runner(
    control: ConsumersControl,
    simulation: ConsumersSimulation,
    simulation_inputs: ConsumersSimulationInputs,
    alarms: ConsumersAlarms,
) -> ConsumersRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)
