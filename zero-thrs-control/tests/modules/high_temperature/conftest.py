from collections.abc import Generator
from datetime import UTC, datetime, timedelta
from typing import Any

from pytest import fixture

from thrs.control.modules.consumers.control import CONSUMERS_MODULE_DESCRIPTION
from thrs.control.modules.consumers.io import ConsumersSensorValues
from thrs.control.modules.high_temperature.io import (
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
)
from thrs.control.modules.pcm.control import PCM_MODULE_DESCRIPTION
from thrs.control.modules.pcm.io import PcmSensorValues
from thrs.control.modules.pvt.control import PVT_MODULE_DESCRIPTION
from thrs.control.modules.pvt.io import PvtSensorValues
from thrs.control.modules.thrusters.control import THRUSTERS_MODULE_DESCRIPTION
from thrs.control.modules.thrusters.io import ThrustersSensorValues
from thrs.input_output.base import CombinedValues, Stamped
from thrs.input_output.definitions.simulation import (
    Boundary,
    HeatSource,
    Pcs,
    Thruster,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.definitions.units import PcsMode
from thrs.orchestration.module import ModuleDescription
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import high_temperature_path

type HighTemperatureSimulation = Simulation[
    CombinedValues,
    CombinedValues,
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
]


@fixture
def simulation_inputs() -> HighTemperatureSimulationInputs:
    return HighTemperatureSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(4300)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(32), flow=Stamped.stamp(64)
        ),
        thrusters_pcs=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        pvt_main_fwd=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_main_aft=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_owners=HeatSource(heat_flow=Stamped.stamp(8000)),
        pvt_seawater_supply=Boundary(
            temperature=Stamped.stamp(32), flow=Stamped.stamp(64)
        ),
        pcm_freshwater_supply=Boundary(
            temperature=Stamped.stamp(40), flow=Stamped.stamp(0)
        ),
        consumers_adsorption_supply=Boundary(
            temperature=Stamped.stamp(60),
            flow=Stamped.stamp(42),
        ),
        consumers_dhw_supply=Boundary(
            temperature=Stamped.stamp(40),
            flow=Stamped.stamp(29),
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def modules() -> dict[str, ModuleDescription[Any, Any, Any, Any, Any]]:
    return {
        "thrusters": THRUSTERS_MODULE_DESCRIPTION,
        "pvt": PVT_MODULE_DESCRIPTION,
        "pcm": PCM_MODULE_DESCRIPTION,
        "consumers": CONSUMERS_MODULE_DESCRIPTION,
    }


@fixture
def simulation(
    simulation_inputs: HighTemperatureSimulationInputs,
) -> Generator[HighTemperatureSimulation]:
    with Fmu(high_temperature_path) as fmu:
        yield Simulation(
            {
                "thrusters": ThrustersSensorValues,
                "pvt": PvtSensorValues,
                "pcm": PcmSensorValues,
                "consumers": ConsumersSensorValues,
            },
            HighTemperatureSimulationOutputs,
            fmu,
            simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )
