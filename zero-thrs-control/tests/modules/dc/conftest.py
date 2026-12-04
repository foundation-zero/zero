from datetime import UTC, datetime, timedelta

from pytest import fixture

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.dc.control import DcAlarms, DcControl
from thrs.control.modules.dc.io import (
    DcControlValues,
    DcSensorValues,
    DcSimulationInputs,
    DcSimulationOutputs,
)
from thrs.control.modules.dc.state import (
    DcControllerState,
    DcControlMode,
    DcParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    ActiveHeatSource,
    Boundary,
    Ugrid,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import dc_path

type DcRunner = SimulationTestRunner[
    DcSensorValues,
    DcControlValues,
    DcSimulationInputs,
    DcSimulationOutputs,
    DcParameters,
    DcControlMode,
    DcControllerState,
]

SEAWATER_TEMPERATURE = 20


@fixture
def simulation_inputs_inactive():
    return DcSimulationInputs(
        dc_brightloop_fwd1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_fwd2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft3=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft4=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_ugrid1=Ugrid(heat_flow=Stamped.stamp(0)),
        dc_ugrid2=Ugrid(heat_flow=Stamped.stamp(0)),
        dc_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        dc_dhw_supply=Boundary(temperature=Stamped.stamp(35), flow=Stamped.stamp(20)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation_inputs_brightloops_aft_active():
    return DcSimulationInputs(
        dc_brightloop_fwd1=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_fwd2=ActiveHeatSource(heat_flow=Stamped.stamp(0)),
        dc_brightloop_aft1=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft2=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft3=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft4=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_ugrid1=Ugrid(heat_flow=Stamped.stamp(0)),
        dc_ugrid2=Ugrid(heat_flow=Stamped.stamp(0)),
        dc_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        dc_dhw_supply=Boundary(temperature=Stamped.stamp(35), flow=Stamped.stamp(20)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation_inputs():
    return DcSimulationInputs(
        dc_brightloop_fwd1=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_fwd2=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft1=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft2=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft3=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_brightloop_aft4=ActiveHeatSource(heat_flow=Stamped.stamp(500)),
        dc_ugrid1=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_ugrid2=Ugrid(heat_flow=Stamped.stamp(2000)),
        dc_seawater_supply=Boundary(
            temperature=Stamped.stamp(SEAWATER_TEMPERATURE), flow=Stamped.stamp(64)
        ),
        dc_dhw_supply=Boundary(temperature=Stamped.stamp(35), flow=Stamped.stamp(20)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture()
def control(simulation) -> DcControl:
    return DcControl(DcParameters(), simulation.time)


@fixture
def alarms() -> DcAlarms:
    return DcAlarms()


@fixture()
def runner(
    control: DcControl, simulation, simulation_inputs, alarms: DcAlarms
) -> DcRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)


@fixture
def simulation(simulation_inputs):
    with Fmu(dc_path) as fmu:
        yield Simulation(
            DcSensorValues,
            DcSimulationOutputs,
            fmu,
            simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )
