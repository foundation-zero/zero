from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.modules.drives.io import DrivesControlValues, DrivesSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    DeltaT,
    Dutypoint,
    LMin,
    PcsMode,
    Tuning,
    ValvePosition,
)
from thrs.orchestration.module import ModuleDescription


class ShorepowerControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"


class PropulsionDrivesControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_standby(self) -> bool:
        return self.mode == "standby"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"

    @property
    def is_cooldown(self) -> bool:
        return self.mode == "cooldown"


class DrivesControlMode(ControlMode):
    shorepower: ShorepowerControlMode
    drives: PropulsionDrivesControlMode

    @property
    def is_shorepower_recovery(self) -> bool:
        return self.shorepower.is_recovery


class DrivesParameters(ThrsValues):
    shorepower_maximum_supply_temperature: Annotated[
        Celsius,
        Field(
            description="Highest supply temperature while shore power is on, also while a pod runs. Above it, the water is cooled with seawater. The shore power converters have run on a supply up to about 50 °C on board; the P&ID gives 35 °C.",
            ge=0,
            le=65,
        ),
    ] = 55
    propulsion_maximum_supply_temperature: Annotated[
        Celsius,
        Field(
            description="Highest supply temperature with only the pods on. Above it, the water is cooled with seawater. The drives need their supply below 65 °C.",
            ge=0,
            le=65,
        ),
    ] = 60
    shorepower_recovery_temperature: Annotated[
        Celsius,
        Field(
            description="While shore power is on, the PID setpoint for the water going to the DHW exchanger. Must be below the shore power maximum supply temperature.",
            ge=0,
            le=65,
        ),
    ] = 40
    propulsion_recovery_temperature: Annotated[
        Celsius,
        Field(
            description="With only the pods on, the PID setpoint for the water going to the DHW exchanger. Must be below the propulsion maximum supply temperature.",
            ge=0,
            le=65,
        ),
    ] = 50
    shorepower_flow_setpoint: Annotated[
        LMin,
        Field(
            description="Total flow the pump aims for through the shore power converters when only shore power is active.",
            ge=0,
            le=100,
        ),
    ] = 20
    shorepower_minimum_flow: Annotated[
        LMin,
        Field(
            description="Flow below which the converters have closed their valves and the pump runs at the shore power minimum pump duty point. Must stay below the flow the pump gives at that duty point, or the pump stays at it.",
            ge=0,
            le=100,
        ),
    ] = 0.5
    shorepower_minimum_pump_dutypoint: Annotated[
        Dutypoint,
        Field(
            description="Lowest pump duty point while shore power is on, also while a pod gets flow. Below it the pump does not push water through the shore power converters: on board 0.4 gave about 1 l/min with the drive valves closed. The shore power minimum flow must stay below the flow the pump gives at this duty point. At least the drives minimum pump duty point.",
        ),
    ] = 0.4
    drives_minimum_pump_dutypoint: Annotated[
        Dutypoint,
        Field(
            description="Lowest pump duty point while only the drives get flow. At most the shore power minimum pump duty point."
        ),
    ] = MINIMUM_PUMP_DUTYPOINT
    propulsion_drives_flow_setpoint: Annotated[
        LMin,
        Field(description="Flow through the two drives of each pod.", ge=0, le=100),
    ] = 30
    flowcontrol_minimum_opening: Annotated[
        ValvePosition,
        Field(
            description="Lowest opening of each pod's flow control valve. The valve sits at it while the pod's drives need no flow, and the flow balancing never closes it further. On board, flow started just above 0.2; with about 90 s full travel, a valve at this opening gives flow within seconds.",
        ),
    ] = 0.2
    cooldown_temperature_difference: Annotated[
        DeltaT,
        Field(
            description="Difference between a drive's return and its supply below which cooldown stops.",
            gt=0,
            le=20,
        ),
    ] = 1
    pump_tuning: Tuning = (0.01, 0.001, 0)
    recovery_mix_tuning: Tuning = (-0.1, -0.0005, 0)
    heat_dump_tuning: Tuning = (0.05, 0.01, 0)
    aft_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    fwd_flow_balance_tuning: Tuning = (0.01, 0.001, 0)

    @model_validator(mode="after")
    def _recovery_below_maximum_supply(self) -> Self:
        if (
            self.shorepower_recovery_temperature
            >= self.shorepower_maximum_supply_temperature
        ):
            raise ValueError(
                "The shore power recovery temperature must be below the shore power "
                "maximum supply temperature"
            )
        if (
            self.propulsion_recovery_temperature
            >= self.propulsion_maximum_supply_temperature
        ):
            raise ValueError(
                "The propulsion recovery temperature must be below the propulsion "
                "maximum supply temperature"
            )
        return self

    @model_validator(mode="after")
    def _shorepower_minimum_pump_dutypoint_at_least_drives(self) -> Self:
        if self.shorepower_minimum_pump_dutypoint < self.drives_minimum_pump_dutypoint:
            raise ValueError(
                "The shore power minimum pump duty point must not be below the drives "
                "minimum pump duty point"
            )
        return self


class DrivesControllers(
    ControllerSet[
        DrivesSensorValues, DrivesControlValues, DrivesParameters, DrivesControlMode
    ]
):
    """The drives controllers, declared with the fields they link to."""


def _minimum_pump_dutypoint(
    parameters: DrivesParameters, mode: DrivesControlMode
) -> Dutypoint:
    if mode.is_shorepower_recovery:
        return parameters.shorepower_minimum_pump_dutypoint
    return parameters.drives_minimum_pump_dutypoint


# Sailing keeps the switch valves open without cooling; if the pod turns out not to
# need that, treat it as off.
_STANDBY_PCS_MODES = {PcsMode.SAILING.value}
_RUNNING_PCS_MODES = {
    PcsMode.PROPULSION.value,
    PcsMode.MANEUVERING.value,
    PcsMode.REGENERATION.value,
}


def _pod_running(pcs: sensor.Pcs) -> bool:
    return pcs.mode.value in _RUNNING_PCS_MODES


def _pod_on(pcs: sensor.Pcs) -> bool:
    return _pod_running(pcs) or pcs.mode.value in _STANDBY_PCS_MODES


class _ShorepowerStateMachine(StateChart["DrivesControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True, enter="_close_shorepower_switches")
    recovery = State(enter="_open_shorepower_switches")

    check_shorepower = recovery.from_(idle, cond="_shorepower_online") | idle.from_(
        recovery, cond="not _shorepower_online"
    )
    apply_idle = idle.to.itself()


class _PropulsionDrivesStateMachine(StateChart["DrivesControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True)
    standby = State()
    recovery = State()
    cooldown = State()

    check_propulsion_drives = (
        recovery.from_(idle, standby, cooldown, cond="_any_pod_running")
        | cooldown.from_(
            recovery, cond="not _any_pod_running and _any_drives_need_flow"
        )
        | standby.from_(
            idle, recovery, cooldown, cond="not _any_drives_need_flow and _any_pod_on"
        )
        | idle.from_(
            standby,
            recovery,
            cooldown,
            cond="not _any_drives_need_flow and not _any_pod_on",
        )
    )


class DrivesControl(
    Control[
        DrivesSensorValues,
        DrivesControlValues,
        DrivesParameters,
        DrivesControlMode,
        "DrivesControllerState",
    ],
    DrivesControllers,
):
    drives_heat_dump_controller = DrivesControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.drives_temperature_supply.temperature
        ),
        actuator=lambda control_values: control_values.drives_mix_exchanger.setpoint,
        target=lambda parameters, mode: (
            parameters.shorepower_maximum_supply_temperature
            if mode.is_shorepower_recovery
            else parameters.propulsion_maximum_supply_temperature
        ),
        tuning=lambda parameters: parameters.heat_dump_tuning,
    )

    drives_recovery_mix_controller = DrivesControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.drives_temperature_recovery.temperature
        ),
        actuator=lambda control_values: control_values.drives_mix_recovery.setpoint,
        target=lambda parameters, mode: (
            parameters.shorepower_recovery_temperature
            if mode.is_shorepower_recovery
            else parameters.propulsion_recovery_temperature
        ),
        tuning=lambda parameters: parameters.recovery_mix_tuning,
    )

    drives_pumps = DrivesControllers.pumps(
        dutypoints=[
            lambda control_values: control_values.drives_pump1.dutypoint,
            lambda control_values: control_values.drives_pump2.dutypoint,
        ]
    )

    drives_pump_controller_shorepower = DrivesControllers.pid(
        measurement=lambda sensor_values: sensor_values.drives_flow_shorepower.flow,
        actuator=drives_pumps,
        target=lambda parameters: parameters.shorepower_flow_setpoint,
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(_minimum_pump_dutypoint, 1),
    )

    drives_aft_flow_controller = DrivesControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.drives_flowcontrol_propdrive_aft.setpoint
        ),
        measurement=[
            lambda sensor_values: sensor_values.drives_flow_propdrive_aft1.flow,
            lambda sensor_values: sensor_values.drives_flow_propdrive_aft2.flow,
        ],
        target=[lambda parameters: parameters.propulsion_drives_flow_setpoint],
        tuning=lambda parameters: parameters.aft_flow_balance_tuning,
        output_limits=(lambda parameters: parameters.flowcontrol_minimum_opening, 1),
    )

    drives_fwd_flow_controller = DrivesControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.drives_flowcontrol_propdrive_fwd.setpoint
        ),
        measurement=[
            lambda sensor_values: sensor_values.drives_flow_propdrive_fwd1.flow,
            lambda sensor_values: sensor_values.drives_flow_propdrive_fwd2.flow,
        ],
        target=[lambda parameters: parameters.propulsion_drives_flow_setpoint],
        tuning=lambda parameters: parameters.fwd_flow_balance_tuning,
        output_limits=(lambda parameters: parameters.flowcontrol_minimum_opening, 1),
    )

    drives_pump_controller_propulsion = DrivesControllers.flow_pump(
        actuator=drives_pumps,
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(_minimum_pump_dutypoint, 1),
    )

    drives_flow_balance = DrivesControllers.flow_balance(
        branches=[drives_aft_flow_controller, drives_fwd_flow_controller],
        pump=drives_pump_controller_propulsion,
        inactive_opening=lambda parameters: parameters.flowcontrol_minimum_opening,
    )

    def __init__(
        self,
        parameters: DrivesParameters,
        time_fn: Callable[[], datetime],
        starting_values: DrivesControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else DrivesControlValues.initial(self._time())
        )
        self._applying_idle = starting_values is not None

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the starting values.
        self._shorepower_state: str = _ShorepowerStateMachine.idle.value
        self._shorepower_state_machine = _ShorepowerStateMachine(
            model=self, state_field="_shorepower_state"
        )
        self._drives_state: str = _PropulsionDrivesStateMachine.idle.value
        self._drives_state_machine = _PropulsionDrivesStateMachine(
            model=self, state_field="_drives_state"
        )
        # A pod's drives need flow while it runs, and after it stops for as long as
        # they are still warm.
        self._aft_drives_need_flow = False
        self._fwd_drives_need_flow = False
        self._build_controllers()

    @property
    def parameters(self) -> DrivesParameters:
        return self._parameters

    def update_parameters(self, parameters: DrivesParameters) -> None:
        self._parameters = parameters

    @property
    def _shorepower_mode(self) -> ShorepowerControlMode:
        return ShorepowerControlMode(mode=self._shorepower_state)

    @property
    def _drives_mode(self) -> PropulsionDrivesControlMode:
        return PropulsionDrivesControlMode(mode=self._drives_state)

    @property
    def mode(self) -> DrivesControlMode:
        return DrivesControlMode(
            shorepower=self._shorepower_mode,
            drives=self._drives_mode,
        )

    def initial(self) -> tuple[DrivesControlValues, DrivesControllerState]:
        timestamp = self._time()
        return (
            DrivesControlValues.initial(timestamp),
            DrivesControllerState.initial(timestamp),
        )

    def control(
        self, sensor_values: DrivesSensorValues
    ) -> tuple[DrivesControlValues, DrivesControllerState]:
        self._shorepower_state_machine.check_shorepower(sensor_values)

        self._aft_drives_need_flow = _pod_running(sensor_values.drives_pcs_aft) or (
            self._aft_drives_need_flow
            and self._drives_warm(
                sensor_values.drives_temperature_propdrives_aft_supply,
                (
                    sensor_values.drives_temperature_propdrive_aft1_return,
                    sensor_values.drives_temperature_propdrive_aft2_return,
                ),
            )
        )
        self._fwd_drives_need_flow = _pod_running(sensor_values.drives_pcs_fwd) or (
            self._fwd_drives_need_flow
            and self._drives_warm(
                sensor_values.drives_temperature_propdrives_fwd_supply,
                (
                    sensor_values.drives_temperature_propdrive_fwd1_return,
                    sensor_values.drives_temperature_propdrive_fwd2_return,
                ),
            )
        )
        self._drives_state_machine.check_propulsion_drives(sensor_values)
        self._set_propdrive_switches(
            (
                self._current_values.drives_switch_propdrive_aft1,
                self._current_values.drives_switch_propdrive_aft2,
            ),
            _pod_on(sensor_values.drives_pcs_aft) or self._aft_drives_need_flow,
        )
        self._set_propdrive_switches(
            (
                self._current_values.drives_switch_propdrive_fwd1,
                self._current_values.drives_switch_propdrive_fwd2,
            ),
            _pod_on(sensor_values.drives_pcs_fwd) or self._fwd_drives_need_flow,
        )

        self._update_circulation()
        if self._applying_idle:
            self._apply_idle()
        self._control_heat_dump(sensor_values)
        self._control_recovery_mix(sensor_values)
        self._control_pump(sensor_values)

        controller_state = DrivesControllerState.from_controllers(
            self,
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)

    @property
    def _drives_flows(self) -> list[bool]:
        return [self._aft_drives_need_flow, self._fwd_drives_need_flow]

    def _update_circulation(self) -> None:
        circulating = self._shorepower_mode.is_recovery or any(self._drives_flows)
        if circulating and self.drives_pumps.active_pump is None:
            self.drives_pumps.activate()
            self.drives_heat_dump_controller.enable()
            self.drives_recovery_mix_controller.enable()
        elif not circulating and self.drives_pumps.active_pump is not None:
            self.drives_pumps.deactivate()
            self.drives_heat_dump_controller.disable()
            self.drives_recovery_mix_controller.disable()

    def _control_pump(self, sensor_values: DrivesSensorValues) -> None:
        if any(self._drives_flows):
            self._control_pump_propulsion(sensor_values)
        else:
            self._stop_flow_balancing()
            self._set_flowcontrol_valves_to_minimum_opening()
            if self._shorepower_mode.is_recovery:
                self._control_pump_shorepower(sensor_values)
            elif self.drives_pump_controller_shorepower.enabled():
                self.drives_pump_controller_shorepower.disable()

    def _control_pump_propulsion(self, sensor_values: DrivesSensorValues) -> None:
        if self.drives_pump_controller_shorepower.enabled():
            self.drives_pump_controller_shorepower.disable()

        if not self.drives_flow_balance.enabled:
            self.drives_flow_balance.enable()
        self.drives_aft_flow_controller.set_active(self._aft_drives_need_flow)
        self.drives_fwd_flow_controller.set_active(self._fwd_drives_need_flow)
        self.drives_flow_balance.step(sensor_values)

    def _control_pump_shorepower(self, sensor_values: DrivesSensorValues) -> None:
        if self.drives_pumps.active_pump is None:
            raise Warning("No pump active while shore power needs cooling")

        controller = self.drives_pump_controller_shorepower
        # The shore power converters regulate their own flow: below the minimum they
        # have closed their valves.
        if (
            sensor_values.drives_flow_shorepower.flow.value
            < self._parameters.shorepower_minimum_flow
        ):
            if controller.enabled():
                controller.disable()
            controller.write(_minimum_pump_dutypoint(self._parameters, self.mode))
        else:
            if not controller.enabled():
                controller.enable()
            controller.step(sensor_values)

    def _stop_flow_balancing(self) -> None:
        if self.drives_flow_balance.enabled:
            self.drives_flow_balance.disable()

    def _set_flowcontrol_valves_to_minimum_opening(self) -> None:
        for valve in (
            self._current_values.drives_flowcontrol_propdrive_aft,
            self._current_values.drives_flowcontrol_propdrive_fwd,
        ):
            valve.setpoint = Stamped(
                value=self._parameters.flowcontrol_minimum_opening,
                timestamp=self._time(),
            )

    def _control_heat_dump(self, sensor_values: DrivesSensorValues) -> None:
        self.drives_heat_dump_controller.step(sensor_values)

    def _control_recovery_mix(self, sensor_values: DrivesSensorValues) -> None:
        self.drives_recovery_mix_controller.step(sensor_values)

    def _shorepower_online(self, sensor_values: DrivesSensorValues) -> bool:
        return sensor_values.drives_shorepower.any_active.value

    def _any_pod_running(self, sensor_values: DrivesSensorValues) -> bool:
        return _pod_running(sensor_values.drives_pcs_aft) or _pod_running(
            sensor_values.drives_pcs_fwd
        )

    def _any_pod_on(self, sensor_values: DrivesSensorValues) -> bool:
        return _pod_on(sensor_values.drives_pcs_aft) or _pod_on(
            sensor_values.drives_pcs_fwd
        )

    def _any_drives_need_flow(self) -> bool:
        return any(self._drives_flows)

    def _drives_warm(
        self,
        temperature_supply: sensor.TemperatureSensor,
        temperature_returns: Sequence[sensor.TemperatureSensor],
    ) -> bool:
        return any(
            temperature_return.temperature.value - temperature_supply.temperature.value
            >= self._parameters.cooldown_temperature_difference
            for temperature_return in temperature_returns
        )

    def _set_propdrive_switches(self, switches: Sequence[Valve], opened: bool) -> None:
        setpoint = Valve.OPEN if opened else Valve.CLOSED
        for switch in switches:
            switch.setpoint = Stamped(value=setpoint, timestamp=self._time())

    def _open_shorepower_switches(self) -> None:
        self._set_shorepower_switches(Valve.OPEN)

    def _close_shorepower_switches(self) -> None:
        self._set_shorepower_switches(Valve.CLOSED)

    def _set_shorepower_switches(self, setpoint: float) -> None:
        for switch in (
            self._current_values.drives_switch_shorepower_supply,
            self._current_values.drives_switch_shorepower_return,
        ):
            switch.setpoint = Stamped(value=setpoint, timestamp=self._time())

    def _apply_idle(self) -> None:
        """Applies idle's outputs to the starting values on a first tick that stays idle."""
        self._shorepower_state_machine.apply_idle()
        if self.drives_pumps.active_pump is None:
            self.drives_pumps.stop()
        self._applying_idle = False


class DrivesControllerState(
    ControlState[DrivesControlValues, DrivesParameters, DrivesControlMode]
):
    drives_heat_dump_controller: Annotated[
        PidControllerValues,
        DrivesControl.drives_heat_dump_controller.values_field,
    ]
    drives_recovery_mix_controller: Annotated[
        PidControllerValues,
        DrivesControl.drives_recovery_mix_controller.values_field,
    ]
    drives_pump_controller_shorepower: Annotated[
        PidControllerValues,
        DrivesControl.drives_pump_controller_shorepower.values_field,
    ]
    drives_pump_controller_propulsion: Annotated[
        PidControllerValues,
        DrivesControl.drives_pump_controller_propulsion.values_field,
    ]
    drives_aft_flow_controller: Annotated[
        PidControllerValues, DrivesControl.drives_aft_flow_controller.values_field
    ]
    drives_fwd_flow_controller: Annotated[
        PidControllerValues, DrivesControl.drives_fwd_flow_controller.values_field
    ]


class DrivesAlarms(
    BaseAlarms[DrivesSensorValues, DrivesControlValues, DrivesControllerState]
):
    pass


DRIVES_MODULE_DESCRIPTION = ModuleDescription(
    DrivesSensorValues,
    DrivesControlValues,
    DrivesParameters,
    DrivesControl,
    DrivesControllerState,
    DrivesAlarms,
)
