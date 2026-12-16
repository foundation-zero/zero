from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Annotated, Literal, Self

from pydantic import Field, model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controllers import PidController, _OldFlowBalanceController
from thrs.control.modules.drives.io import DrivesControlValues, DrivesSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues, component_meta
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    DeltaT,
    LMin,
    PcsMode,
    Ratio,
    Tuning,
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
            description="Flow below which the pump will run at minimum speed, since the converters will have closed their valves. Set it below the flow the converters draw at low load.",
            ge=0,
            le=100,
        ),
    ] = 1
    propulsion_drives_flow_setpoint: Annotated[
        LMin,
        Field(description="Flow through the two drives of each pod.", ge=0, le=100),
    ] = 30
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


class DrivesControllerState(
    ControlState[DrivesControlValues, DrivesParameters, DrivesControlMode]
):
    drives_heat_dump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_recovery_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_pump_controller_shorepower: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_pump_controller_propulsion: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_aft_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_fwd_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]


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
        DrivesControllerState,
    ]
):
    def __init__(
        self,
        parameters: DrivesParameters,
        time_fn: Callable[[], datetime],
    ) -> None:
        self._parameters = parameters
        self._time = time_fn
        self._current_values = DrivesControlValues.initial(self._time())

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the initial control values.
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
        self._most_recently_active_pump: Literal["pump1", "pump2"] | None = None
        self._active_pump: Pump | None = None
        self._heat_dump_controller = PidController[Ratio, Celsius](
            initial=self._current_values.drives_mix_exchanger.setpoint.value,
            setpoint=lambda: (
                self._parameters.shorepower_maximum_supply_temperature
                if self._shorepower_mode.is_recovery
                else self._parameters.propulsion_maximum_supply_temperature
            ),
            tuning=lambda: self._parameters.heat_dump_tuning,
            time_fn=self._time,
        )

        self._recovery_mix_controller = PidController[Ratio, Celsius](
            initial=self._current_values.drives_mix_recovery.setpoint.value,
            setpoint=lambda: (
                self._parameters.shorepower_recovery_temperature
                if self._shorepower_mode.is_recovery
                else self._parameters.propulsion_recovery_temperature
            ),
            tuning=lambda: self._parameters.recovery_mix_tuning,
            time_fn=self._time,
        )

        self._pump_controller_shorepower = PidController[Ratio, LMin](
            initial=self._current_values.drives_pump1.dutypoint.value,
            setpoint=lambda: self._parameters.shorepower_flow_setpoint,
            tuning=lambda: self._parameters.pump_tuning,
            time_fn=self._time,
            output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
        )

        self._pump_controller_propulsion = PidController[Ratio, LMin](
            initial=self._current_values.drives_pump1.dutypoint.value,
            setpoint=0,  # Overwritten by the flow balance controller
            tuning=lambda: self._parameters.pump_tuning,
            time_fn=self._time,
            output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
        )

        self._aft_flow_controller = PidController[Ratio, LMin](
            initial=self._current_values.drives_flowcontrol_propdrive_aft.setpoint.value,
            setpoint=lambda: self._parameters.propulsion_drives_flow_setpoint,
            tuning=lambda: self._parameters.aft_flow_balance_tuning,
            time_fn=self._time,
        )

        self._fwd_flow_controller = PidController[Ratio, LMin](
            initial=self._current_values.drives_flowcontrol_propdrive_fwd.setpoint.value,
            setpoint=lambda: self._parameters.propulsion_drives_flow_setpoint,
            tuning=lambda: self._parameters.fwd_flow_balance_tuning,
            time_fn=self._time,
        )

        self._flow_balance_controller = _OldFlowBalanceController(
            [
                self._current_values.drives_flowcontrol_propdrive_aft,
                self._current_values.drives_flowcontrol_propdrive_fwd,
            ],
            [self._aft_flow_controller, self._fwd_flow_controller],
            self._time,
            self._active_pump,
            self._pump_controller_propulsion,
        )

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
        self._control_heat_dump(sensor_values)
        self._control_recovery_mix(sensor_values)
        self._control_pump(sensor_values)

        controller_state = DrivesControllerState(
            drives_heat_dump_controller=self._heat_dump_controller.values(),
            drives_recovery_mix_controller=self._recovery_mix_controller.values(),
            drives_pump_controller_shorepower=self._pump_controller_shorepower.values(),
            drives_pump_controller_propulsion=self._pump_controller_propulsion.values(),
            drives_aft_flow_controller=self._aft_flow_controller.values(),
            drives_fwd_flow_controller=self._fwd_flow_controller.values(),
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)

    @property
    def _drives_flows(self) -> list[bool]:
        return [self._aft_drives_need_flow, self._fwd_drives_need_flow]

    def _update_circulation(self) -> None:
        circulating = self._shorepower_mode.is_recovery or any(self._drives_flows)
        if circulating and self._active_pump is None:
            self._activate_pump()
            self._heat_dump_controller.enable()
            self._recovery_mix_controller.enable()
        elif not circulating and self._active_pump is not None:
            self._deactivate_pump()
            self._heat_dump_controller.disable()
            self._recovery_mix_controller.disable()

    def _control_pump(self, sensor_values: DrivesSensorValues) -> None:
        if any(self._drives_flows):
            self._control_pump_propulsion(sensor_values)
        else:
            self._stop_flow_balancing()
            self._open_flowcontrol_valves()
            if self._shorepower_mode.is_recovery:
                self._control_pump_shorepower(sensor_values)
            elif self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.disable()

    def _control_pump_propulsion(self, sensor_values: DrivesSensorValues) -> None:
        if self._pump_controller_shorepower.enabled():
            self._pump_controller_shorepower.disable()

        if self._flow_balance_controller.enabled:
            self._flow_balance_controller.set_active_valves(self._drives_flows)
        else:
            self._flow_balance_controller.enable(self._drives_flows)

        self._flow_balance_controller.set_pump(self._active_pump)
        self._flow_balance_controller(
            [
                sensor_values.drives_flow_propdrive_aft1.flow.value
                + sensor_values.drives_flow_propdrive_aft2.flow.value,
                sensor_values.drives_flow_propdrive_fwd1.flow.value
                + sensor_values.drives_flow_propdrive_fwd2.flow.value,
            ]
        )

    def _control_pump_shorepower(self, sensor_values: DrivesSensorValues) -> None:
        if self._active_pump is None:
            raise Warning("No pump active while shore power needs cooling")

        flow = sensor_values.drives_flow_shorepower.flow.value
        # The shore power converters regulate their own flow: below the minimum they
        # have closed, so the pump idles instead of pushing against them.
        if flow < self._parameters.shorepower_minimum_flow:
            if self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.disable()
            dutypoint = MINIMUM_PUMP_DUTYPOINT
        else:
            if not self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.enable()
            dutypoint = self._pump_controller_shorepower(flow)

        self._active_pump.dutypoint = Stamped(value=dutypoint, timestamp=self._time())

    def _stop_flow_balancing(self) -> None:
        if self._flow_balance_controller.enabled:
            self._flow_balance_controller.disable()

    def _open_flowcontrol_valves(self) -> None:
        for valve in (
            self._current_values.drives_flowcontrol_propdrive_aft,
            self._current_values.drives_flowcontrol_propdrive_fwd,
        ):
            valve.setpoint = Stamped(value=Valve.OPEN, timestamp=self._time())

    def _control_heat_dump(self, sensor_values: DrivesSensorValues) -> None:
        if self._heat_dump_controller.enabled():
            self._current_values.drives_mix_exchanger.setpoint = Stamped(
                value=self._heat_dump_controller(
                    sensor_values.drives_temperature_supply.temperature.value
                ),
                timestamp=self._time(),
            )

    def _control_recovery_mix(self, sensor_values: DrivesSensorValues) -> None:
        if self._recovery_mix_controller.enabled():
            self._current_values.drives_mix_recovery.setpoint = Stamped(
                value=self._recovery_mix_controller(
                    sensor_values.drives_temperature_recovery.temperature.value
                ),
                timestamp=self._time(),
            )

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

    def _activate_pump(self) -> None:
        if self._active_pump:
            raise Warning("A pump was already active upon selecting")

        if self._most_recently_active_pump == "pump1":
            self._most_recently_active_pump = "pump2"
            self._active_pump = self._current_values.drives_pump2
        else:
            self._most_recently_active_pump = "pump1"
            self._active_pump = self._current_values.drives_pump1

        self._active_pump.on = Stamped(value=True, timestamp=self._time())

    def _deactivate_pump(self) -> None:
        if not self._active_pump:
            raise Warning("No pump active when deactivating")

        self._active_pump.on = Stamped(value=False, timestamp=self._time())
        self._active_pump = None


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
