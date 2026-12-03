from collections.abc import Callable
from datetime import datetime
from typing import Literal

from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controllers import FlowBalanceController, PidController
from thrs.control.modules.drives.io import DrivesControlValues, DrivesSensorValues
from thrs.control.modules.drives.propulsion import (
    PropulsionControl,
    PropulsionSideSensors,
)
from thrs.control.modules.drives.state import (
    DrivesControllerState,
    DrivesControlMode,
    DrivesParameters,
    ShorepowerControlMode,
)
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Pump, Valve
from thrs.input_output.definitions.units import Celsius, LMin, Ratio
from thrs.orchestration.module import ModuleDescription

PUMP_MINIMUM_DUTYPOINT: Ratio = 0.1


class _ShorepowerStateMachine(StateChart["DrivesControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True, enter="_close_shorepower_switches")
    recovery = State(enter="_open_shorepower_switches")

    check_shorepower = recovery.from_(idle, cond="_shorepower_online") | idle.from_(
        recovery, cond="not _shorepower_online"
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
        self._propulsion = PropulsionControl(
            [
                [
                    self._current_values.drives_switch_propdrive_aft1,
                    self._current_values.drives_switch_propdrive_aft2,
                ],
                [
                    self._current_values.drives_switch_propdrive_fwd1,
                    self._current_values.drives_switch_propdrive_fwd2,
                ],
            ],
            lambda: self._parameters.cooldown_temperature_difference,
            self._time,
        )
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
            output_limits=(PUMP_MINIMUM_DUTYPOINT, 1),
        )

        self._pump_controller_propulsion = PidController[Ratio, LMin](
            initial=self._current_values.drives_pump1.dutypoint.value,
            setpoint=0,  # Overwritten by the flow balance controller
            tuning=lambda: self._parameters.pump_tuning,
            time_fn=self._time,
            output_limits=(PUMP_MINIMUM_DUTYPOINT, 1),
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

        self._flow_balance_controller = FlowBalanceController(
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

    def update_parameters(self, parameters: DrivesParameters):
        self._parameters = parameters

    @property
    def _shorepower_mode(self) -> ShorepowerControlMode:
        return ShorepowerControlMode(mode=self._shorepower_state)

    @property
    def mode(self) -> DrivesControlMode:
        return DrivesControlMode(
            shorepower=self._shorepower_mode,
            propulsion=self._propulsion.mode,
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
        self._propulsion.check(
            [
                PropulsionSideSensors(
                    pcs=sensor_values.drives_pcs_aft,
                    temperature_supply=sensor_values.drives_temperature_propdrives_aft_supply,
                    temperature_returns=[
                        sensor_values.drives_temperature_propdrive_aft1_return,
                        sensor_values.drives_temperature_propdrive_aft2_return,
                    ],
                ),
                PropulsionSideSensors(
                    pcs=sensor_values.drives_pcs_fwd,
                    temperature_supply=sensor_values.drives_temperature_propdrives_fwd_supply,
                    temperature_returns=[
                        sensor_values.drives_temperature_propdrive_fwd1_return,
                        sensor_values.drives_temperature_propdrive_fwd2_return,
                    ],
                ),
            ]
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
    def _propulsion_flows(self) -> list[bool]:
        return self._propulsion.sides_needing_flow

    def _update_circulation(self):
        circulating = self._shorepower_mode.is_recovery or any(self._propulsion_flows)
        if circulating and self._active_pump is None:
            self._activate_pump()
            self._heat_dump_controller.enable()
            self._recovery_mix_controller.enable()
        elif not circulating and self._active_pump is not None:
            self._deactivate_pump()
            self._heat_dump_controller.disable()
            self._recovery_mix_controller.disable()

    def _control_pump(self, sensor_values: DrivesSensorValues):
        if any(self._propulsion_flows):
            self._control_pump_propulsion(sensor_values)
        else:
            self._stop_flow_balancing()
            self._open_flowcontrol_valves()
            if self._shorepower_mode.is_recovery:
                self._control_pump_shorepower(sensor_values)
            elif self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.disable()

    def _control_pump_propulsion(self, sensor_values: DrivesSensorValues):
        if self._pump_controller_shorepower.enabled():
            self._pump_controller_shorepower.disable()

        if self._flow_balance_controller.enabled:
            self._flow_balance_controller.set_active_valves(self._propulsion_flows)
        else:
            self._flow_balance_controller.enable(self._propulsion_flows)

        self._flow_balance_controller.set_pump(self._active_pump)
        self._flow_balance_controller(
            [
                sensor_values.drives_flow_propdrive_aft1.flow.value
                + sensor_values.drives_flow_propdrive_aft2.flow.value,
                sensor_values.drives_flow_propdrive_fwd1.flow.value
                + sensor_values.drives_flow_propdrive_fwd2.flow.value,
            ]
        )

    def _control_pump_shorepower(self, sensor_values: DrivesSensorValues):
        if self._active_pump is None:
            raise Warning("No pump active while shore power needs cooling")

        flow = sensor_values.drives_flow_shorepower.flow.value
        # The shore power converters regulate their own flow: below the minimum they
        # have closed, so the pump idles instead of pushing against them.
        if flow < self._parameters.shorepower_minimum_flow:
            if self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.disable()
            dutypoint = PUMP_MINIMUM_DUTYPOINT
        else:
            if not self._pump_controller_shorepower.enabled():
                self._pump_controller_shorepower.enable()
            dutypoint = self._pump_controller_shorepower(flow)

        self._active_pump.dutypoint = Stamped(value=dutypoint, timestamp=self._time())

    def _stop_flow_balancing(self):
        if self._flow_balance_controller.enabled:
            self._flow_balance_controller.disable()

    def _open_flowcontrol_valves(self):
        for valve in (
            self._current_values.drives_flowcontrol_propdrive_aft,
            self._current_values.drives_flowcontrol_propdrive_fwd,
        ):
            valve.setpoint = Stamped(value=Valve.OPEN, timestamp=self._time())

    def _control_heat_dump(self, sensor_values: DrivesSensorValues):
        if self._heat_dump_controller.enabled():
            self._current_values.drives_mix_exchanger.setpoint = Stamped(
                value=self._heat_dump_controller(
                    sensor_values.drives_temperature_supply.temperature.value
                ),
                timestamp=self._time(),
            )

    def _control_recovery_mix(self, sensor_values: DrivesSensorValues):
        if self._recovery_mix_controller.enabled():
            self._current_values.drives_mix_recovery.setpoint = Stamped(
                value=self._recovery_mix_controller(
                    sensor_values.drives_temperature_recovery.temperature.value
                ),
                timestamp=self._time(),
            )

    def _shorepower_online(self, sensor_values: DrivesSensorValues) -> bool:
        return sensor_values.drives_shorepower.any_active.value

    def _open_shorepower_switches(self):
        self._set_shorepower_switches(Valve.OPEN)

    def _close_shorepower_switches(self):
        self._set_shorepower_switches(Valve.CLOSED)

    def _set_shorepower_switches(self, setpoint: float):
        for switch in (
            self._current_values.drives_switch_shorepower_supply,
            self._current_values.drives_switch_shorepower_return,
        ):
            switch.setpoint = Stamped(value=setpoint, timestamp=self._time())

    def _activate_pump(self):
        if self._active_pump:
            raise Warning("A pump was already active upon selecting")

        if self._most_recently_active_pump == "pump1":
            self._most_recently_active_pump = "pump2"
            self._active_pump = self._current_values.drives_pump2
        else:
            self._most_recently_active_pump = "pump1"
            self._active_pump = self._current_values.drives_pump1

        self._active_pump.on = Stamped(value=True, timestamp=self._time())

    def _deactivate_pump(self):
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
