from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated, Self

from pydantic import Field, model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controllers import (
    PcmChargeController,
    PidController,
    _OldFlowBalanceController,
)
from thrs.control.modules.pcm.io import PcmControlValues, PcmSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues, component_meta
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import (
    PCM_HEATING_ELEMENT_POWER,
    PCM_MODULE1_FRESHWATER_PURGE_VOLUME,
    PCM_MODULE1_PURGE_VOLUME,
    PcmChargeControllerValues,
    PcmChargeStatus,
    PcmChargingState,
    PidControllerValues,
)
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    LMin,
    Ratio,
    Seconds,
    Tuning,
)
from thrs.orchestration.module import ModuleDescription


class PcmControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_supplying(self) -> bool:
        return self.mode == "supplying"

    @property
    def is_charging(self) -> bool:
        return self.mode == "charging"

    @property
    def is_boosting(self) -> bool:
        return self.mode == "boosting"


class PcmParameters(ThrsValues):
    pcm_discharge_flow: LMin = 5
    pcm_charge_flow: LMin = 5
    minimum_charging_temperature: Annotated[
        Celsius,
        Field(description="Range for thermal charging", ge=65, le=80),
    ] = 65
    pump_tuning: Tuning = (0.01, 0.001, 0)
    charging_requested: Annotated[
        bool,
        Field(description="Keep trying to charge the PCM modules while possible"),
    ] = False
    supplying_requested: Annotated[
        bool,
        Field(
            description="Keep trying to supply heat from the PCM modules while possible"
        ),
    ] = False
    grace_period: Annotated[
        Seconds,
        Field(
            description="Grace period after entering charging/supplying before the stall guard checks a module's charging_state",
            ge=0,
        ),
    ] = 120
    stall_duration: Annotated[
        Seconds,
        Field(
            description="How long a module's charging_state may fail to show it actually (dis)charging before it is dropped as stalled",
            ge=0,
        ),
    ] = 120
    retry_delay: Annotated[
        Seconds,
        Field(
            description="Lockout before retrying a mode after all its modules stalled and were dropped",
            ge=0,
        ),
    ] = 600
    module1_flow_balance_tuning: Tuning = (0.05, 0.01, 0)
    module2_flow_balance_tuning: Tuning = (0.05, 0.01, 0)
    module3_flow_balance_tuning: Tuning = (0.05, 0.01, 0)
    module4_flow_balance_tuning: Tuning = (0.05, 0.01, 0)

    @model_validator(mode="after")
    def check_not_both_requested(self) -> Self:
        if self.charging_requested and self.supplying_requested:
            raise ValueError("Charging and supplying cannot both be requested")
        return self

    @model_validator(mode="after")
    def check_charging_can_anchor_full(self) -> Self:
        if self.pcm_charge_flow <= 0:
            raise ValueError("PCM charge flow must be greater than zero")
        bound = PcmChargeController.minimum_charging_temperature(self.pcm_charge_flow)
        if self.minimum_charging_temperature <= bound:
            raise ValueError(
                f"Minimum charging temperature must be above {bound:.1f} C at a "
                f"charge flow of {self.pcm_charge_flow} l/min"
            )
        return self


class PcmControllerState(ControlState[PcmControlValues, PcmParameters, PcmControlMode]):
    pcm_pump_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pcm_module1_charge_controller: Annotated[
        PcmChargeControllerValues,
        component_meta(component_type="pcm_charge_controller"),
    ]
    pcm_module2_charge_controller: Annotated[
        PcmChargeControllerValues,
        component_meta(component_type="pcm_charge_controller"),
    ]
    pcm_module3_charge_controller: Annotated[
        PcmChargeControllerValues,
        component_meta(component_type="pcm_charge_controller"),
    ]
    pcm_module4_charge_controller: Annotated[
        PcmChargeControllerValues,
        component_meta(component_type="pcm_charge_controller"),
    ]
    pcm_module1_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pcm_module2_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pcm_module3_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pcm_module4_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]


class _PcmStateMachine(StateChart["PcmControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    # TODO: re-enable both checks as soon as boosting has transitions, or drop boosting
    validate_disconnected_states = False
    validate_trap_states = False

    supplying = State(
        enter=[
            "_set_valves_to_supplying",
            "_activate_pump",
            "_start_mode_tracking",
        ],
        exit="_deactivate_pump",
    )
    charging = State(enter=["_set_valves_to_charging", "_start_mode_tracking"])
    boosting = State(enter="_set_valves_to_boosting")
    idle = State(
        initial=True,
        enter=["_set_valves_to_idle", "_disable_flow_balancing"],
        exit="_enable_flow_balancing",
    )

    try_supplying = supplying.from_(idle, cond="_supplying_available")
    check_supplying_conditions = idle.from_(supplying, cond="_supplying_should_stop")
    try_charging = charging.from_(idle, cond="_charging_available")
    check_charging_conditions = idle.from_(charging, cond="_charging_should_stop")


class PcmControl(
    Control[
        PcmSensorValues,
        PcmControlValues,
        PcmParameters,
        PcmControlMode,
        PcmControllerState,
    ]
):
    def __init__(
        self,
        parameters: PcmParameters,
        time_fn: Callable[[], datetime],
    ) -> None:
        self._parameters = parameters
        self._time = time_fn
        self._current_values = PcmControlValues.initial(self._time())
        self._mode_entered_at: datetime | None = None
        self._module_last_active: dict[PcmChargeController, datetime] = {}
        self._dropped_modules: set[PcmChargeController] = set()
        self._charging_retry_until: datetime | None = None
        self._supplying_retry_until: datetime | None = None

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the initial control values.
        self._state: str = _PcmStateMachine.idle.value
        self._state_machine = _PcmStateMachine(model=self, state_field="_state")
        self._pump_flow_controller = PidController[Ratio, LMin](
            self._current_values.pcm_pump.dutypoint.value,
            0,
            lambda: self._parameters.pump_tuning,
            self._time,
            output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
        )

        self._module1_flow_controller = PidController[Ratio, LMin](
            self._current_values.pcm_flowcontrol_module1.setpoint.value,
            0,
            lambda: self._parameters.module1_flow_balance_tuning,
            self._time,
        )

        self._module2_flow_controller = PidController[Ratio, LMin](
            self._current_values.pcm_flowcontrol_module2.setpoint.value,
            0,
            lambda: self._parameters.module2_flow_balance_tuning,
            self._time,
        )

        self._module3_flow_controller = PidController[Ratio, LMin](
            self._current_values.pcm_flowcontrol_module3.setpoint.value,
            0,
            lambda: self._parameters.module3_flow_balance_tuning,
            self._time,
        )

        self._module4_flow_controller = PidController[Ratio, LMin](
            self._current_values.pcm_flowcontrol_module4.setpoint.value,
            0,
            lambda: self._parameters.module4_flow_balance_tuning,
            self._time,
        )

        self._flow_balance_controller = _OldFlowBalanceController(
            [
                self._current_values.pcm_flowcontrol_module1,
                self._current_values.pcm_flowcontrol_module2,
                self._current_values.pcm_flowcontrol_module3,
                self._current_values.pcm_flowcontrol_module4,
            ],
            [
                self._module1_flow_controller,
                self._module2_flow_controller,
                self._module3_flow_controller,
                self._module4_flow_controller,
            ],
            self._time,
            self._current_values.pcm_pump,
            self._pump_flow_controller,
        )

        self._module1_charge_controller = PcmChargeController(
            self._time,
            (PCM_MODULE1_PURGE_VOLUME, PCM_MODULE1_FRESHWATER_PURGE_VOLUME),
            heating_power=PCM_HEATING_ELEMENT_POWER,
        )
        self._module2_charge_controller = PcmChargeController(self._time)
        self._module3_charge_controller = PcmChargeController(self._time)
        self._module4_charge_controller = PcmChargeController(self._time)

    @property
    def parameters(self) -> PcmParameters:
        return self._parameters

    @property
    def mode(self) -> PcmControlMode:
        return PcmControlMode(mode=self._state)

    def initial(self) -> tuple[PcmControlValues, PcmControllerState]:
        timestamp = self._time()
        return (
            PcmControlValues.initial(timestamp),
            PcmControllerState.initial(timestamp),
        )

    def update_parameters(self, parameters: PcmParameters) -> None:
        self._parameters = parameters

    def control(
        self, sensor_values: PcmSensorValues
    ) -> tuple[PcmControlValues, PcmControllerState]:
        self._state_machine.try_supplying(sensor_values)
        self._state_machine.try_charging(sensor_values)

        if self.mode.is_charging:
            self._update_dropped_modules(
                PcmChargingState.CHARGING, PcmChargeStatus.FULL
            )
            self._set_charging_flow_setpoints(sensor_values)
            self._state_machine.check_charging_conditions(sensor_values)
        elif self.mode.is_supplying:
            self._update_dropped_modules(
                PcmChargingState.DISCHARGING, PcmChargeStatus.EMPTY
            )
            self._set_supplying_flow_setpoints(sensor_values)
            self._state_machine.check_supplying_conditions(sensor_values)

        controller_state = self._update_controllers(sensor_values)

        return (self._current_values, controller_state)

    def _update_controllers(self, sensor_values: PcmSensorValues) -> PcmControllerState:
        self._control_flow_balance(sensor_values)

        self._module1_charge_controller(
            sensor_values.pcm_heat_module1,
            sensor_values.pcm_heat_module1_freshwater,
            heating=self._current_values.pcm_module1.on.value,
        )
        self._module2_charge_controller(sensor_values.pcm_heat_module2)
        self._module3_charge_controller(sensor_values.pcm_heat_module3)
        self._module4_charge_controller(sensor_values.pcm_heat_module4)

        return PcmControllerState(
            pcm_pump_flow_controller=self._pump_flow_controller.values(),
            pcm_module1_charge_controller=self._module1_charge_controller.values(),
            pcm_module2_charge_controller=self._module2_charge_controller.values(),
            pcm_module3_charge_controller=self._module3_charge_controller.values(),
            pcm_module4_charge_controller=self._module4_charge_controller.values(),
            pcm_module1_flow_controller=self._module1_flow_controller.values(),
            pcm_module2_flow_controller=self._module2_flow_controller.values(),
            pcm_module3_flow_controller=self._module3_flow_controller.values(),
            pcm_module4_flow_controller=self._module4_flow_controller.values(),
            parameters=self._parameters,
            control_mode=self.mode,
        )

    def _modules(self) -> list[PcmChargeController]:
        return [
            self._module1_charge_controller,
            self._module2_charge_controller,
            self._module3_charge_controller,
            self._module4_charge_controller,
        ]

    def _eligible(
        self, module: PcmChargeController, exhausted: PcmChargeStatus
    ) -> bool:
        return module.charge_status is not exhausted

    def _active(self, module: PcmChargeController, exhausted: PcmChargeStatus) -> bool:
        """Eligible and not dropped as stalled this cycle."""
        return self._eligible(module, exhausted) and module not in self._dropped_modules

    def _valves_settled(
        self, sensor_values: PcmSensorValues, tolerance: Ratio = 0.05
    ) -> bool:
        pairs = [
            (
                self._current_values.pcm_switch_charging_return,
                sensor_values.pcm_switch_charging_return,
            ),
            (
                self._current_values.pcm_switch_discharging,
                sensor_values.pcm_switch_discharging,
            ),
            (
                self._current_values.pcm_switch_charging_supply,
                sensor_values.pcm_switch_charging_supply,
            ),
            (
                self._current_values.pcm_switch_consumers,
                sensor_values.pcm_switch_consumers,
            ),
        ]
        return all(
            abs(sensor_valve.position_rel.value - control_valve.setpoint.value)
            <= tolerance
            for control_valve, sensor_valve in pairs
        )

    def _locked_out(self, until: datetime | None) -> bool:
        return until is not None and self._time() < until

    def _charging_available(self, sensor_values: PcmSensorValues) -> bool:
        return (
            self._parameters.charging_requested
            and self._valves_settled(sensor_values)
            and sensor_values.pcm_temperature_producers_return.temperature.value
            > self._parameters.minimum_charging_temperature
            and any(
                self._eligible(module, PcmChargeStatus.FULL)
                for module in self._modules()
            )
            and not self._locked_out(self._charging_retry_until)
        )

    def _supplying_available(self, sensor_values: PcmSensorValues) -> bool:
        return (
            self._parameters.supplying_requested
            and self._valves_settled(sensor_values)
            and any(
                self._eligible(module, PcmChargeStatus.EMPTY)
                for module in self._modules()
            )
            and not self._locked_out(self._supplying_retry_until)
        )

    def _charging_should_stop(self, sensor_values: PcmSensorValues) -> bool:
        if not any(
            self._active(module, PcmChargeStatus.FULL) for module in self._modules()
        ):
            if self._dropped_modules:
                self._charging_retry_until = self._time() + timedelta(
                    seconds=self._parameters.retry_delay
                )
            return True
        return not self._parameters.charging_requested

    def _supplying_should_stop(self, sensor_values: PcmSensorValues) -> bool:
        if not any(
            self._active(module, PcmChargeStatus.EMPTY) for module in self._modules()
        ):
            if self._dropped_modules:
                self._supplying_retry_until = self._time() + timedelta(
                    seconds=self._parameters.retry_delay
                )
            return True
        return not self._parameters.supplying_requested

    def _start_mode_tracking(self, sensor_values: PcmSensorValues) -> None:
        entered_at = self._time()
        self._mode_entered_at = entered_at
        grace_end = entered_at + timedelta(seconds=self._parameters.grace_period)
        self._module_last_active = dict.fromkeys(self._modules(), grace_end)
        self._dropped_modules = set()

    def _update_dropped_modules(
        self, expected_state: PcmChargingState, exhausted: PcmChargeStatus
    ) -> None:
        if self._mode_entered_at is None:
            return
        grace_elapsed = (
            self._time() - self._mode_entered_at
        ).total_seconds() >= self._parameters.grace_period

        # Exhausted modules get no flow, so they never (dis)charge; don't drop them.
        for module in self._modules():
            if not self._active(module, exhausted):
                continue
            if module.charging_state is expected_state:
                self._module_last_active[module] = self._time()
            elif (
                grace_elapsed
                and (self._time() - self._module_last_active[module]).total_seconds()
                >= self._parameters.stall_duration
            ):
                self._dropped_modules.add(module)

    def _set_supplying_flow_setpoints(self, sensor_values: PcmSensorValues) -> None:
        self._flow_balance_controller.set_pump(self._current_values.pcm_pump)
        actives = [
            self._active(module, PcmChargeStatus.EMPTY) for module in self._modules()
        ]

        self._flow_balance_controller.set_active_valves(actives)
        self._flow_balance_controller.set_setpoints(
            [
                self.parameters.pcm_discharge_flow if is_active else 0.0
                for is_active in actives
            ]
        )

    def _set_charging_flow_setpoints(self, sensor_values: PcmSensorValues) -> None:
        self._flow_balance_controller.set_pump(None)
        actives = [
            self._active(module, PcmChargeStatus.FULL) for module in self._modules()
        ]

        self._flow_balance_controller.set_active_valves(actives)
        self._flow_balance_controller.set_setpoints(
            [
                self.parameters.pcm_charge_flow if is_active else 0.0
                for is_active in actives
            ]
        )

    def _disable_flow_balancing(self, sensor_values: PcmSensorValues) -> None:
        self._flow_balance_controller.disable()

    def _enable_flow_balancing(self, sensor_values: PcmSensorValues) -> None:
        self._flow_balance_controller.enable([True, True, True, True])

    def _control_flow_balance(self, sensor_values: PcmSensorValues) -> None:
        self._flow_balance_controller(
            [
                sensor_values.pcm_flow_module1.flow.value,
                sensor_values.pcm_flow_module2.flow.value,
                sensor_values.pcm_flow_module3.flow.value,
                sensor_values.pcm_flow_module4.flow.value,
            ]
        )

    def _set_valves_to_idle(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_switch_charging_return.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_discharging.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_charging_supply.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_consumers.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _set_valves_to_supplying(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_switch_charging_return.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_discharging.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.pcm_switch_charging_supply.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_consumers.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _set_valves_to_charging(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_switch_charging_return.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.pcm_switch_discharging.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_charging_supply.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.pcm_switch_consumers.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _set_valves_to_boosting(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_switch_charging_return.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )
        self._current_values.pcm_switch_discharging.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.pcm_switch_charging_supply.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.pcm_switch_consumers.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )

    def _activate_pump(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_pump.on = Stamped(value=True, timestamp=self._time())

    def _deactivate_pump(self, sensor_values: PcmSensorValues) -> None:
        self._current_values.pcm_pump.on = Stamped(value=False, timestamp=self._time())


class PcmAlarms(BaseAlarms[PcmSensorValues, PcmControlValues, PcmControllerState]):
    pass


PCM_MODULE_DESCRIPTION = ModuleDescription(
    PcmSensorValues,
    PcmControlValues,
    PcmParameters,
    PcmControl,
    PcmControllerState,
    PcmAlarms,
)
