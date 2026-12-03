from collections.abc import Generator
from datetime import UTC, datetime, timedelta

from pytest import fixture

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.drives.control import DrivesAlarms, DrivesControl
from thrs.control.modules.drives.io import (
    DrivesControlValues,
    DrivesSensorValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.control.modules.drives.state import (
    DrivesControllerState,
    DrivesControlMode,
    DrivesParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    ActiveHeatSource,
    Boundary,
    HeatSource,
    PropulsionDrive,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import drives_path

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

SEAWATER_TEMPERATURE = 20


@fixture
def simulation_inputs_inactive() -> DrivesSimulationInputs:
    return DrivesSimulationInputs(
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_dhw_supply=Boundary(
            temperature=Stamped.stamp(20), flow=Stamped.stamp(29)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation_inputs_all_drives_active() -> DrivesSimulationInputs:
    return DrivesSimulationInputs(
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(2800)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(1250)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_dhw_supply=Boundary(
            temperature=Stamped.stamp(20), flow=Stamped.stamp(29)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation_inputs_shorepower() -> DrivesSimulationInputs:
    return DrivesSimulationInputs(
        drives_oil_cooler_aft=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_oil_cooler_fwd=HeatSource(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft1=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_aft2=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_fwd1=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_propdrive_fwd2=PropulsionDrive(heat_flow=Stamped.stamp(0)),
        drives_shorepower=ActiveHeatSource(heat_flow=Stamped.stamp(15000)),
        drives_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        drives_dhw_supply=Boundary(
            temperature=Stamped.stamp(20), flow=Stamped.stamp(29)
        ),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation(
    simulation_inputs_all_drives_active: DrivesSimulationInputs,
) -> Generator[DrivesSimulation]:
    with Fmu(drives_path) as fmu:
        yield Simulation(
            DrivesSensorValues,
            DrivesSimulationOutputs,
            fmu,
            simulation_inputs_all_drives_active,
            datetime.now(UTC),
            timedelta(seconds=1),
        )


@fixture()
def control(simulation: DrivesSimulation) -> DrivesControl:
    return DrivesControl(DrivesParameters(), simulation.time)


@fixture
def alarms() -> DrivesAlarms:
    return DrivesAlarms()


@fixture()
def runner(
    control: DrivesControl,
    simulation: DrivesSimulation,
    simulation_inputs_all_drives_active: DrivesSimulationInputs,
    alarms: DrivesAlarms,
) -> DrivesRunner:
    return SimulationTestRunner(
        simulation, simulation_inputs_all_drives_active, control, alarms
    )
