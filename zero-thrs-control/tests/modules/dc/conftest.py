from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from functools import reduce
from typing import cast

import pytest

from tests.helpers.simulation_runner import SimulationTestRunner
from thrs.control.modules.dc.control import (
    DcAlarms,
    DcControl,
    DcControllerState,
    DcControlMode,
    DcParameters,
)
from thrs.control.modules.dc.io import (
    DcControlValues,
    DcSensorValues,
    DcSimulationInputs,
    DcSimulationOutputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.simulation import (
    ActiveHeatSource,
    Boundary,
    Ugrid,
)
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.definitions.units import Celsius, LMin, Watt
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu

SEAWATER_TEMPERATURE = 20

type DcSimulation = Simulation[
    DcSensorValues,
    DcControlValues,
    DcSimulationInputs,
    DcSimulationOutputs,
]

type DcRunner = SimulationTestRunner[
    DcSensorValues,
    DcControlValues,
    DcSimulationInputs,
    DcSimulationOutputs,
    DcParameters,
    DcControlMode,
    DcControllerState,
]


@dataclass(frozen=True)
class ConverterGroup:
    """One converter group and the names of its components, which follow a pattern."""

    mode_field: str
    component_infix: str
    converters: tuple[str, ...]
    heat_flow: Watt
    flow_setpoint: LMin

    def __str__(self) -> str:
        return self.mode_field

    @property
    def branches(self) -> range:
        return range(1, len(self.converters) + 1)

    def with_running(
        self, simulation_inputs: DcSimulationInputs, *branches: int
    ) -> DcSimulationInputs:
        """The inputs with only the converters on `branches` of this group running."""
        return simulation_inputs.model_copy(
            update={
                converter: type(getattr(simulation_inputs, converter))(
                    heat_flow=Stamped.stamp(self.heat_flow if branch in branches else 0)
                )
                for branch, converter in zip(
                    self.branches, self.converters, strict=True
                )
            }
        )

    def mode(self, mode: DcControlMode) -> str:
        return getattr(mode, self.mode_field).mode

    def flow(self, sensor_values: DcSensorValues, branch: int) -> LMin:
        return getattr(
            sensor_values, f"dc_flow_{self.component_infix}{branch}"
        ).flow.value

    def return_temperature(self, sensor_values: DcSensorValues, branch: int) -> Celsius:
        return getattr(
            sensor_values, f"dc_temperature_{self.component_infix}{branch}_return"
        ).temperature.value

    def switch(self, control_values: DcControlValues, branch: int) -> Valve:
        return getattr(control_values, f"dc_switch_{self.component_infix}{branch}")

    def pump(self, control_values: DcControlValues) -> Pump:
        return getattr(control_values, f"dc_pump_{self.component_infix}")

    def mix(self, control_values: DcControlValues) -> Valve:
        return getattr(control_values, f"dc_mix_{self.component_infix}")

    def pump_controller(
        self, controller_state: DcControllerState
    ) -> PidControllerValues:
        return getattr(controller_state, f"dc_{self.mode_field}_pump_controller")

    def warmup_mix_controller(
        self, controller_state: DcControllerState
    ) -> PidControllerValues:
        return getattr(controller_state, f"dc_{self.mode_field}_warmup_mix_controller")


BRIGHTLOOPS_AFT = ConverterGroup(
    "brightloops_aft",
    "aft",
    tuple(f"dc_brightloop_aft{branch}" for branch in range(1, 5)),
    heat_flow=500,
    flow_setpoint=DcParameters().brightloop_flow_setpoint,
)
BRIGHTLOOPS_FWD = ConverterGroup(
    "brightloops_fwd",
    "fwd",
    tuple(f"dc_brightloop_fwd{branch}" for branch in range(1, 3)),
    heat_flow=500,
    flow_setpoint=DcParameters().brightloop_flow_setpoint,
)
UGRIDS = ConverterGroup(
    "ugrids",
    "ugrid",
    tuple(f"dc_ugrid{branch}" for branch in range(1, 3)),
    heat_flow=2000,
    flow_setpoint=DcParameters().ugrid_flow_setpoint,
)
CONVERTER_GROUPS = (BRIGHTLOOPS_AFT, BRIGHTLOOPS_FWD, UGRIDS)


@pytest.fixture(params=CONVERTER_GROUPS, ids=str)
def group(request: pytest.FixtureRequest) -> ConverterGroup:
    return cast(ConverterGroup, request.param)


@pytest.fixture
def simulation_inputs_inactive() -> DcSimulationInputs:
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


@pytest.fixture
def simulation_inputs(
    simulation_inputs_inactive: DcSimulationInputs,
) -> DcSimulationInputs:
    return reduce(
        lambda inputs, group: group.with_running(inputs, *group.branches),
        CONVERTER_GROUPS,
        simulation_inputs_inactive,
    )


@pytest.fixture
def simulation(dc_fmu: Fmu, simulation_inputs: DcSimulationInputs) -> DcSimulation:
    return Simulation(
        DcSensorValues,
        DcSimulationOutputs,
        dc_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )


@pytest.fixture
def control(simulation: DcSimulation) -> DcControl:
    return DcControl(DcParameters(), simulation.time)


@pytest.fixture
def alarms(simulation: DcSimulation) -> DcAlarms:
    return DcAlarms(simulation.time)


@pytest.fixture
def runner(
    control: DcControl,
    simulation: DcSimulation,
    simulation_inputs: DcSimulationInputs,
    alarms: DcAlarms,
) -> DcRunner:
    return SimulationTestRunner(simulation, simulation_inputs, control, alarms)
