from collections.abc import Generator
from datetime import UTC, datetime, timedelta

from pytest import fixture

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.dhw.control import (
    DhwAlarms,
    DhwControl,
    Tank,
    TanksController,
)
from thrs.control.modules.dhw.io import (
    DhwControlValues,
    DhwSensorValues,
    DhwSimulationInputs,
    DhwSimulationOutputs,
)
from thrs.control.modules.dhw.state import (
    DhwControllerState,
    DhwControlMode,
    DhwParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.simulation import (
    Boundary,
    FlowBoundary,
    HvacExchanger,
    OverpressureTemperatureBoundary,
    TemperatureBoundary,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import dhw_path

type DhwSimulation = Simulation[
    DhwSensorValues,
    DhwControlValues,
    DhwSimulationInputs,
    DhwSimulationOutputs,
]

type DhwRunner = SimulationTestRunner[
    DhwSensorValues,
    DhwControlValues,
    DhwSimulationInputs,
    DhwSimulationOutputs,
    DhwParameters,
    DhwControlMode,
    DhwControllerState,
]


@fixture
def simulation_inputs() -> DhwSimulationInputs:
    return DhwSimulationInputs(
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
            heat_flow=Stamped.stamp(300), maximum_temperature=Stamped.stamp(35)
        ),
        dhw_seawater_supply=TemperatureBoundary(temperature=Stamped.stamp(32)),
        dhw_hotwater_demand=FlowBoundary(flow=Stamped.stamp(20)),
        mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)),
    )


@fixture
def simulation(
    simulation_inputs: DhwSimulationInputs,
) -> Generator[DhwSimulation]:
    with Fmu(dhw_path) as fmu:
        yield Simulation[
            DhwSensorValues, DhwControlValues, DhwSimulationInputs, DhwSimulationOutputs
        ](
            DhwSensorValues,
            DhwSimulationOutputs,
            fmu,
            simulation_inputs,
            datetime.now(UTC),
            timedelta(seconds=1),
        )


@fixture
def control(parameters: DhwParameters, simulation: DhwSimulation) -> DhwControl:
    return DhwControl(parameters, simulation.time)


@fixture
def alarms() -> DhwAlarms:
    return DhwAlarms()


@fixture
def parameters() -> DhwParameters:
    return DhwParameters(
        heatpump_boosting_enabled=True,
        ht_boosting_enabled=True,
        heatpump_flow_setpoint=25,
        heatpump_temperature_setpoint=65,
        ht_boosting_flow_setpoint=10,
        minimum_tank_temperature=55,
        maximum_tank_temperature=60,
        ht_boosting_minimum_delta=2,
        drives_flowcontrol_minimum_setpoint=0.1,
        dc_flowcontrol_minimum_setpoint=0.1,
        filling_temperature_setpoint=40,
        minimum_tank_level=30,
        maximum_tank_level=260,
        full_level_lower_band=220,
        tank1_enabled=True,
        tank2_enabled=True,
        tank3_enabled=True,
        pump_flow_tuning=(0.01, 0.001, 0.0),
        dc_flow_tuning=(-0.01, -0.001, 0.0),
        drives_flow_tuning=(-0.01, -0.001, 0.0),
    )


@fixture()
def runner(
    control: DhwControl,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
    alarms: DhwAlarms,
) -> DhwRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)


@fixture
def sensor_values() -> DhwSensorValues:
    return DhwSensorValues.initial()


@fixture
def tanks_controller(parameters: DhwParameters) -> TanksController:
    control_values = DhwControlValues.initial()
    return TanksController(
        tank1=Tank(
            inlet=control_values.dhw_switch_tank1_inlet,
            outlet=control_values.dhw_switch_tank1_outlet,
            boosting_supply_valve=control_values.dhw_switch_tank1_boosting_supply,
            boosting_return_valve=control_values.dhw_switch_tank1_boosting_return,
            enabled=parameters.tank1_enabled,
        ),
        tank2=Tank(
            inlet=control_values.dhw_switch_tank2_inlet,
            outlet=control_values.dhw_switch_tank2_outlet,
            boosting_supply_valve=control_values.dhw_switch_tank2_boosting_supply,
            boosting_return_valve=control_values.dhw_switch_tank2_boosting_return,
            enabled=parameters.tank2_enabled,
        ),
        tank3=Tank(
            inlet=control_values.dhw_switch_tank3_inlet,
            outlet=control_values.dhw_switch_tank3_outlet,
            boosting_supply_valve=control_values.dhw_switch_tank3_boosting_supply,
            boosting_return_valve=control_values.dhw_switch_tank3_boosting_return,
            enabled=parameters.tank3_enabled,
        ),
        time_fn=datetime.now,
    )
