from collections.abc import Generator
from datetime import UTC, datetime, timedelta

from pytest import fixture

from thrs.control.modules.adsorption.control import AdsorptionControl
from thrs.control.modules.adsorption.io import (
    AdsorptionControlValues,
    AdsorptionSensorValues,
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
)
from thrs.control.modules.adsorption.state import AdsorptionParameters
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    AdsorptionChiller,
    Boundary,
    TemperatureBoundary,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import adsorption_path

type AdsorptionSimulation = Simulation[
    AdsorptionSensorValues,
    AdsorptionControlValues,
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
]


@fixture
def simulation_inputs() -> AdsorptionSimulationInputs:
    return AdsorptionSimulationInputs(
        adsorption_cooling_supply=TemperatureBoundary(temperature=Stamped.stamp(20.0)),
        adsorption_seawater_supply=Boundary(
            temperature=Stamped.stamp(32.0), flow=Stamped.stamp(64.0)
        ),
        adsorption_available_cold_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(20.0)
        ),
        adsorption_available_hot_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(65.0)
        ),
        adsorption_available_seawater_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(30.0)
        ),
        adsorption_chiller=AdsorptionChiller(free_cooling=Stamped.stamp(False)),
        adsorption_consumers_supply=Boundary(
            temperature=Stamped.stamp(60.0), flow=Stamped.stamp(42.0)
        ),
        adsorption_dhw_supply=Boundary(
            temperature=Stamped.stamp(40.0), flow=Stamped.stamp(45.0)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def control(simulation: AdsorptionSimulation) -> AdsorptionControl:
    return AdsorptionControl(AdsorptionParameters(), simulation.time)


@fixture
def simulation(
    simulation_inputs: AdsorptionSimulationInputs,
) -> Generator[AdsorptionSimulation]:
    with Fmu(adsorption_path) as fmu:
        yield Simulation(
            AdsorptionSensorValues,
            AdsorptionSimulationOutputs,
            fmu,
            simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )
