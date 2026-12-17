from collections.abc import Callable, Sequence
from datetime import datetime
from typing import Literal

from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controllers import FlowBalanceController, PidController
from thrs.control.modules.drives.io import DrivesControlValues, DrivesSensorValues
from thrs.control.modules.drives.state import (
    DrivesControllerState,
    DrivesControlMode,
    DrivesParameters,
    PropulsionDrivesControlMode,
    ShorepowerControlMode,
)
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    Dutypoint,
    LMin,
    PcsMode,
    Ratio,
)
from thrs.orchestration.module import ModuleDescription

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
        DrivesControllerState,
    ]
):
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
        # The pump that runs is the next to be activated.
        self._most_recently_active_pump: Literal["pump1", "pump2"] | None = (
            "pump1" if self._current_values.drives_pump2.on.value else None
        )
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
            start_from=lambda: self._current_values.drives_mix_exchanger.setpoint.value,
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
            start_from=lambda: self._current_values.drives_mix_recovery.setpoint.value,
        )

        self._pump_controller_shorepower = PidController[Ratio, LMin](
            initial=self._current_values.drives_pump1.dutypoint.value,
            setpoint=lambda: self._parameters.shorepower_flow_setpoint,
            tuning=lambda: self._parameters.pump_tuning,
            time_fn=self._time,
            output_limits=lambda: (self._minimum_pump_dutypoint, 1),
            start_from=lambda: self._active_dutypoint,
        )

        self._pump_controller_propulsion = PidController[Ratio, LMin](
            initial=self._current_values.drives_pump1.dutypoint.value,
            setpoint=0,  # Overwritten by the flow balance controller
            tuning=lambda: self._parameters.pump_tuning,
            time_fn=self._time,
            output_limits=lambda: (self._minimum_pump_dutypoint, 1),
            start_from=lambda: self._active_dutypoint,
        )

        self._aft_flow_controller = PidController[Ratio, LMin](
            initial=self._current_values.drives_flowcontrol_propdrive_aft.setpoint.value,
            setpoint=lambda: self._parameters.propulsion_drives_flow_setpoint,
            tuning=lambda: self._parameters.aft_flow_balance_tuning,
            time_fn=self._time,
            output_limits=lambda: (self._parameters.flowcontrol_minimum_opening, 1),
            start_from=lambda: (
                self._current_values.drives_flowcontrol_propdrive_aft.setpoint.value
            ),
        )

        self._fwd_flow_controller = PidController[Ratio, LMin](
            initial=self._current_values.drives_flowcontrol_propdrive_fwd.setpoint.value,
            setpoint=lambda: self._parameters.propulsion_drives_flow_setpoint,
            tuning=lambda: self._parameters.fwd_flow_balance_tuning,
            time_fn=self._time,
            output_limits=lambda: (self._parameters.flowcontrol_minimum_opening, 1),
            start_from=lambda: (
                self._current_values.drives_flowcontrol_propdrive_fwd.setpoint.value
            ),
        )

        self._flow_balance_controller = FlowBalanceController(
            [
                self._current_values.drives_flowcontrol_propdrive_aft,
                self._current_values.drives_flowcontrol_propdrive_fwd,
            ],
            [self._aft_flow_controller, self._fwd_flow_controller],
            self._time,
            self._active_pump,
            self._pump_controller_propulsion,
            inactive_opening=lambda: self._parameters.flowcontrol_minimum_opening,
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
    def _minimum_pump_dutypoint(self) -> Dutypoint:
        if self._shorepower_mode.is_recovery:
            return self._parameters.shorepower_minimum_pump_dutypoint
        return MINIMUM_PUMP_DUTYPOINT

    @property
    def _active_dutypoint(self) -> Dutypoint:
        if self._active_pump is None:
            raise Warning("No pump active to start the pump controller from")
        return self._active_pump.dutypoint.value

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
            self._set_flowcontrol_valves_to_minimum_opening()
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
            dutypoint = self._minimum_pump_dutypoint
        else:
            if not self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.enable()
            dutypoint = self._pump_controller_shorepower(flow)

        self._active_pump.dutypoint = Stamped(value=dutypoint, timestamp=self._time())

    def _stop_flow_balancing(self) -> None:
        if self._flow_balance_controller.enabled:
            self._flow_balance_controller.disable()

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

    def _apply_idle(self) -> None:
        """Applies idle's outputs to the starting values on a first tick that stays idle."""
        self._shorepower_state_machine.apply_idle()
        if self._active_pump is None:
            self._stop_pumps()
        self._applying_idle = False

    def _activate_pump(self) -> None:
        if self._active_pump:
            raise Warning("A pump was already active upon selecting")

        if self._most_recently_active_pump == "pump1":
            self._most_recently_active_pump = "pump2"
            self._active_pump = self._current_values.drives_pump2
        else:
            self._most_recently_active_pump = "pump1"
            self._active_pump = self._current_values.drives_pump1

        self._stop_pumps()
        self._active_pump.on = Stamped(value=True, timestamp=self._time())

    def _stop_pumps(self) -> None:
        for pump in (
            self._current_values.drives_pump1,
            self._current_values.drives_pump2,
        ):
            pump.on = Stamped(value=False, timestamp=self._time())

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
