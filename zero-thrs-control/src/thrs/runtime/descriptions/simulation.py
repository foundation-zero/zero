from dataclasses import dataclass
from typing import Any, Literal

from thrs.control.modules.adsorption.control import ADSORPTION_MODULE_DESCRIPTION
from thrs.control.modules.adsorption.io import (
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
)
from thrs.control.modules.consumers.control import CONSUMERS_MODULE_DESCRIPTION
from thrs.control.modules.consumers.io import (
    ConsumersSimulationInputs,
    ConsumersSimulationOutputs,
)
from thrs.control.modules.dc.control import DC_MODULE_DESCRIPTION
from thrs.control.modules.dc.io import DcSimulationInputs, DcSimulationOutputs
from thrs.control.modules.dhw.control import DHW_MODULE_DESCRIPTION
from thrs.control.modules.dhw.io import DhwSimulationInputs, DhwSimulationOutputs
from thrs.control.modules.drives.control import DRIVES_MODULE_DESCRIPTION
from thrs.control.modules.drives.io import (
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.control.modules.high_temperature.io import (
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
)
from thrs.control.modules.pcm.control import PCM_MODULE_DESCRIPTION
from thrs.control.modules.pcm.io import PcmSimulationInputs, PcmSimulationOutputs
from thrs.control.modules.pvt.control import PVT_MODULE_DESCRIPTION
from thrs.control.modules.pvt.io import PvtSimulationInputs, PvtSimulationOutputs
from thrs.control.modules.thrs.io import (
    ThrsSimulationInputs,
    ThrsSimulationOutputs,
    thrs_cosimulation,
)
from thrs.control.modules.thrusters.control import THRUSTERS_MODULE_DESCRIPTION
from thrs.control.modules.thrusters.io import (
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    ActiveHeatSource,
    AdsorptionChiller,
    Boundary,
    FlowBoundary,
    HeatSource,
    HvacExchanger,
    OverpressureTemperatureBoundary,
    Pcs,
    PropulsionDrive,
    TemperatureBoundary,
    Thruster,
    Ugrid,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.definitions.units import PcsMode
from thrs.orchestration.module import ModuleDescription
from thrs.orchestration.simulation import SimulationDescription
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import (
    adsorption_path,
    consumers_path,
    dc_path,
    dhw_path,
    drives_path,
    high_temperature_path,
    pcm_path,
    pvt_path,
    thrusters_path,
)

SEAWATER_TEMPERATURE = 20.0

SIMULATION_INPUTS = {
    "thrusters": ThrustersSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000.0)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(4300.0)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64.0)
        ),
        thrusters_pcm_supply=TemperatureBoundary(temperature=Stamped.stamp(40.0)),
        thrusters_pcs=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "pvt": PvtSimulationInputs(
        pvt_main_fwd=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_main_aft=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_owners=HeatSource(heat_flow=Stamped.stamp(8000)),
        pvt_pcm_supply=TemperatureBoundary(temperature=Stamped.stamp(50)),
        pvt_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(50)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "pcm": PcmSimulationInputs(
        pcm_thrusters_supply=Boundary(
            temperature=Stamped.stamp(70), flow=Stamped.stamp(40)
        ),
        pcm_pvt_supply=Boundary(temperature=Stamped.stamp(70), flow=Stamped.stamp(50)),
        pcm_consumers_supply=TemperatureBoundary(temperature=Stamped.stamp(30)),
        pcm_freshwater_supply=Boundary(
            temperature=Stamped.stamp(40), flow=Stamped.stamp(0)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "consumers": ConsumersSimulationInputs(
        consumers_dhw_supply=Boundary(
            temperature=Stamped.stamp(30.0),
            flow=Stamped.stamp(10.0),
        ),
        consumers_adsorption_supply=Boundary(
            temperature=Stamped.stamp(30.0),
            flow=Stamped.stamp(10.0),
        ),
        consumers_pcm_supply=Boundary(
            temperature=Stamped.stamp(60.0), flow=Stamped.stamp(10.0)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "adsorption": AdsorptionSimulationInputs(
        adsorption_cooling_supply=TemperatureBoundary(temperature=Stamped.stamp(20.0)),
        adsorption_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64.0)
        ),
        adsorption_available_cold_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(20.0)
        ),
        adsorption_available_hot_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(65.0)
        ),
        adsorption_available_seawater_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE)
        ),
        adsorption_chiller=AdsorptionChiller(free_cooling=Stamped.stamp(False)),
        adsorption_consumers_supply=Boundary(
            temperature=Stamped.stamp(60.0), flow=Stamped.stamp(42.0)
        ),
        adsorption_dhw_supply=Boundary(
            temperature=Stamped.stamp(40.0), flow=Stamped.stamp(45.0)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "high_temperature": HighTemperatureSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000.0)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(0.0)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE),
            flow=Stamped.stamp(64.0),
        ),
        thrusters_pcs=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        pvt_main_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        pvt_main_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        pvt_owners=HeatSource(heat_flow=Stamped.stamp(0)),
        pvt_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(50)
        ),
        pcm_freshwater_supply=Boundary(
            temperature=Stamped.stamp(40.0),
            flow=Stamped.stamp(0.0),
        ),
        consumers_adsorption_supply=Boundary(
            temperature=Stamped.stamp(30.0),
            flow=Stamped.stamp(0.0),
        ),
        consumers_dhw_supply=Boundary(
            temperature=Stamped.stamp(30.0),
            flow=Stamped.stamp(0.0),
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "dhw": DhwSimulationInputs(
        dhw_drives_supply=Boundary(
            temperature=Stamped.stamp(50),
            flow=Stamped.stamp(35),
        ),
        dhw_dc_supply=Boundary(
            temperature=Stamped.stamp(60),
            flow=Stamped.stamp(60),
        ),
        dhw_adsorption_supply=Boundary(
            temperature=Stamped.stamp(40),
            flow=Stamped.stamp(45),
        ),
        dhw_consumers_supply=Boundary(
            temperature=Stamped.stamp(60),
            flow=Stamped.stamp(60),
        ),
        dhw_freshwater_supply=OverpressureTemperatureBoundary(
            temperature=Stamped.stamp(20),
            overpressure=Stamped.stamp(0.1),
        ),
        dhw_hvac_exchanger=HvacExchanger(
            heat_flow=Stamped.stamp(300), maximum_temperature=Stamped.stamp(36)
        ),
        dhw_seawater_supply=TemperatureBoundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE)
        ),
        dhw_hotwater_demand=FlowBoundary(flow=Stamped.stamp(30)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "drives": DrivesSimulationInputs(
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(15000)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_dhw_supply=Boundary(
            temperature=Stamped.stamp(50),
            flow=Stamped.stamp(35),  # TODO: Validate if initials are correct
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "dc": DcSimulationInputs(
        dc_brightloop_fwd1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_fwd2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft3=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft4=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_ugrid1=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_ugrid2=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        dc_dhw_supply=Boundary(
            temperature=Stamped.stamp(60),
            flow=Stamped.stamp(60),  # TODO: Validate if initials are correct
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
    "thrs": ThrsSimulationInputs(
        thrusters_thruster_aft=Thruster(heat_flow=Stamped.stamp(9000)),
        thrusters_thruster_fwd=Thruster(heat_flow=Stamped.stamp(4300)),
        thrusters_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        thrusters_pcs=Pcs(mode=Stamped.stamp(PcsMode.PROPULSION)),
        pvt_main_fwd=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_main_aft=HeatSource(heat_flow=Stamped.stamp(16000)),
        pvt_owners=HeatSource(heat_flow=Stamped.stamp(8000)),
        pvt_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        pcm_freshwater_supply=Boundary(
            temperature=Stamped.stamp(40), flow=Stamped.stamp(0)
        ),
        adsorption_cooling_supply=TemperatureBoundary(temperature=Stamped.stamp(20.0)),
        adsorption_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64.0)
        ),
        adsorption_available_hot_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(65.0)
        ),
        adsorption_available_cold_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(20.0)
        ),
        adsorption_available_seawater_temperature=TemperatureBoundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE)
        ),
        adsorption_chiller=AdsorptionChiller(free_cooling=Stamped.stamp(False)),
        dhw_freshwater_supply=OverpressureTemperatureBoundary(
            temperature=Stamped.stamp(20), overpressure=Stamped.stamp(0.1)
        ),
        dhw_hvac_exchanger=HvacExchanger(
            heat_flow=Stamped.stamp(300), maximum_temperature=Stamped.stamp(35)
        ),
        dhw_seawater_supply=TemperatureBoundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE)
        ),
        dhw_hotwater_demand=FlowBoundary(flow=Stamped.stamp(20)),
        dc_brightloop_fwd1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_fwd2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft3=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft4=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_ugrid1=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_ugrid2=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(15000)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    ),
}


type ModeName = Literal[
    "thrusters",
    "pvt",
    "pcm",
    "consumers",
    "adsorption",
    "drives",
    "dc",
    "high_temperature",
    "dhw",
    "thrs",
]


@dataclass
class Mode:
    name: ModeName
    control_modules: dict[str, ModuleDescription[Any, Any, Any, Any, Any]]
    simulation_description: SimulationDescription | None


def lookup_mode(mode_name: ModeName) -> Mode:
    return next(m for m in MODES if m.name == mode_name)


MODES: list[Mode] = [
    Mode(
        name="thrusters",
        control_modules={"thrusters": THRUSTERS_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            ThrustersSimulationOutputs,
            lambda: Fmu(thrusters_path),
            SIMULATION_INPUTS["thrusters"],
        ),
    ),
    Mode(
        name="pvt",
        control_modules={"pvt": PVT_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            PvtSimulationOutputs,
            lambda: Fmu(pvt_path),
            SIMULATION_INPUTS["pvt"],
        ),
    ),
    Mode(
        name="pcm",
        control_modules={"pcm": PCM_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            PcmSimulationOutputs,
            lambda: Fmu(pcm_path),
            SIMULATION_INPUTS["pcm"],
        ),
    ),
    Mode(
        name="consumers",
        control_modules={"consumers": CONSUMERS_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            ConsumersSimulationOutputs,
            lambda: Fmu(consumers_path),
            SIMULATION_INPUTS["consumers"],
        ),
    ),
    Mode(
        name="adsorption",
        control_modules={"adsorption": ADSORPTION_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            AdsorptionSimulationOutputs,
            lambda: Fmu(adsorption_path),
            SIMULATION_INPUTS["adsorption"],
        ),
    ),
    Mode(
        name="drives",
        control_modules={"drives": DRIVES_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            DrivesSimulationOutputs,
            lambda: Fmu(drives_path),
            SIMULATION_INPUTS["drives"],
        ),
    ),
    Mode(
        name="dc",
        control_modules={"dc": DC_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            DcSimulationOutputs,
            lambda: Fmu(dc_path),
            SIMULATION_INPUTS["dc"],
        ),
    ),
    Mode(
        name="dhw",
        control_modules={"dhw": DHW_MODULE_DESCRIPTION},
        simulation_description=SimulationDescription(
            DhwSimulationOutputs,
            lambda: Fmu(dhw_path),
            SIMULATION_INPUTS["dhw"],
        ),
    ),
    Mode(
        name="high_temperature",
        control_modules={
            "thrusters": THRUSTERS_MODULE_DESCRIPTION,
            "pvt": PVT_MODULE_DESCRIPTION,
            "pcm": PCM_MODULE_DESCRIPTION,
            "consumers": CONSUMERS_MODULE_DESCRIPTION,
        },
        simulation_description=SimulationDescription(
            HighTemperatureSimulationOutputs,
            lambda: Fmu(high_temperature_path),
            SIMULATION_INPUTS["high_temperature"],
        ),
    ),
    Mode(
        name="thrs",
        control_modules={
            "thrusters": THRUSTERS_MODULE_DESCRIPTION,
            "pvt": PVT_MODULE_DESCRIPTION,
            "pcm": PCM_MODULE_DESCRIPTION,
            "consumers": CONSUMERS_MODULE_DESCRIPTION,
            "adsorption": ADSORPTION_MODULE_DESCRIPTION,
            "drives": DRIVES_MODULE_DESCRIPTION,
            "dc": DC_MODULE_DESCRIPTION,
            "dhw": DHW_MODULE_DESCRIPTION,
        },
        simulation_description=SimulationDescription(
            ThrsSimulationOutputs,
            lambda: thrs_cosimulation,
            SIMULATION_INPUTS["thrs"],
        ),
    ),
]
