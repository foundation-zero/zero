from datetime import UTC, datetime, timedelta

import pytest

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.drives.control import (
    DrivesAlarms,
    DrivesControl,
    DrivesControllerState,
    DrivesControlMode,
    DrivesParameters,
)
from thrs.control.modules.drives.io import (
    DrivesControlValues,
    DrivesSensorValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    ActiveHeatSource,
    Boundary,
    HeatSource,
    Pcs,
    PropulsionDrive,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.definitions.units import PcsMode, Watt
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu

SEAWATER_TEMPERATURE = 20
SHOREPOWER_HEAT: Watt = 15000
AFT_DRIVE_HEAT: Watt = 2800
FWD_DRIVE_HEAT: Watt = 1250

type DrivesSimulation = Simulation[
    DrivesSensorValues,
    DrivesControlValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
]

type DrivesRunner = SimulationTestRunner[
    DrivesSensorValues,
    DrivesControlValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
    DrivesParameters,
    DrivesControlMode,
    DrivesControllerState,
]


def drives_inputs(
    *,
    shorepower: Watt = 0,
    pcs_aft: PcsMode = PcsMode.OFF,
    pcs_fwd: PcsMode = PcsMode.OFF,
    aft_drive_heat: Watt = 0,
    fwd_drive_heat: Watt = 0,
) -> DrivesSimulationInputs:
    return DrivesSimulationInputs(
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(aft_drive_heat)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(aft_drive_heat)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(fwd_drive_heat)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(fwd_drive_heat)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(shorepower)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_dhw_supply=Boundary(
            temperature=Stamped.stamp(20), flow=Stamped.stamp(29)
        ),
        drives_pcs_aft=Pcs(mode=Stamped.stamp(pcs_aft)),
        drives_pcs_fwd=Pcs(mode=Stamped.stamp(pcs_fwd)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@pytest.fixture
def simulation_inputs_inactive() -> DrivesSimulationInputs:
    return drives_inputs()


@pytest.fixture
def simulation(
    drives_fmu: Fmu, simulation_inputs_inactive: DrivesSimulationInputs
) -> DrivesSimulation:
    return Simulation(
        DrivesSensorValues,
        DrivesSimulationOutputs,
        drives_fmu,
        simulation_inputs_inactive,
        datetime.now(UTC),
        timedelta(seconds=1),
    )


@pytest.fixture
def parameters() -> DrivesParameters:
    return DrivesParameters()


@pytest.fixture
def control(
    simulation: DrivesSimulation, parameters: DrivesParameters
) -> DrivesControl:
    return DrivesControl(parameters, simulation.time)


@pytest.fixture
def alarms(simulation: DrivesSimulation) -> DrivesAlarms:
    return DrivesAlarms(simulation.time)


@pytest.fixture
def runner(
    control: DrivesControl,
    simulation: DrivesSimulation,
    simulation_inputs_inactive: DrivesSimulationInputs,
    alarms: DrivesAlarms,
) -> DrivesRunner:
    return SimulationTestRunner(simulation, simulation_inputs_inactive, control, alarms)
