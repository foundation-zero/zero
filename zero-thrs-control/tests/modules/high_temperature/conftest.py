from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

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

type HighTemperatureSimulation = Simulation[
    CombinedValues,
    CombinedValues,
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
]


@pytest.fixture
def simulation_inputs() -> HighTemperatureSimulationInputs:
    return HighTemperatureSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(4300)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(32), flow=Stamped.stamp(64)
        ),
        thrusters_pcs_aft=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        thrusters_pcs_fwd=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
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


@pytest.fixture
def modules() -> dict[str, ModuleDescription[Any, Any, Any, Any, Any]]:
    return {
        "thrusters": THRUSTERS_MODULE_DESCRIPTION,
        "pvt": PVT_MODULE_DESCRIPTION,
        "pcm": PCM_MODULE_DESCRIPTION,
        "consumers": CONSUMERS_MODULE_DESCRIPTION,
    }


@pytest.fixture
def simulation(
    high_temperature_fmu: Fmu,
    simulation_inputs: HighTemperatureSimulationInputs,
) -> HighTemperatureSimulation:
    return Simulation(
        {
            "thrusters": ThrustersSensorValues,
            "pvt": PvtSensorValues,
            "pcm": PcmSensorValues,
            "consumers": ConsumersSensorValues,
        },
        HighTemperatureSimulationOutputs,
        high_temperature_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )
