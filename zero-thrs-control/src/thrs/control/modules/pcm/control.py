from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated, Self

from pydantic import Field, model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.controllers import PcmChargeController
from thrs.control.modules.pcm.io import PcmControlValues, PcmSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import (
    PCM_HEATING_ELEMENT_POWER,
    PCM_MODULE1_FRESHWATER_PURGE_VOLUME,
    PCM_MODULE1_PURGE_VOLUME,
    PCM_MODULE_PURGE_VOLUME,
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
    module1_flow_tuning: Tuning = (0.05, 0.01, 0)
    module2_flow_tuning: Tuning = (0.05, 0.01, 0)
    module3_flow_tuning: Tuning = (0.05, 0.01, 0)
    module4_flow_tuning: Tuning = (0.05, 0.01, 0)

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


class PcmControllers(ControllerSet[PcmSensorValues, PcmControlValues, PcmParameters]):
    """The pcm controllers, declared with the fields they link to."""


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
            "_enable_flow_balancing",
            "_start_mode_tracking",
        ],
        exit=["_deactivate_pump", "_disable_flow_balancing"],
    )
    charging = State(
        enter=["_set_valves_to_charging", "_deactivate_pump", "_start_mode_tracking"],
        exit="_disable_charging_flow_control",
    )
    boosting = State(enter="_set_valves_to_boosting")
    idle = State(
        initial=True,
        enter=["_set_valves_to_idle", "_deactivate_pump"],
    )

    try_supplying = supplying.from_(idle, cond="_supplying_available")
    check_supplying_conditions = idle.from_(supplying, cond="_supplying_should_stop")
    try_charging = charging.from_(idle, cond="_charging_available")
    check_charging_conditions = idle.from_(charging, cond="_charging_should_stop")
    apply_idle = idle.to.itself()


class PcmControl(
    Control[
        PcmSensorValues,
        PcmControlValues,
        PcmParameters,
        PcmControlMode,
        "PcmControllerState",
    ],
    PcmControllers,
):
    pcm_module1_flow_controller = PcmControllers.flow_branch(
        actuator=lambda control_values: control_values.pcm_flowcontrol_module1.setpoint,
        measurement=lambda sensor_values: sensor_values.pcm_flow_module1.flow,
        target=[
            lambda parameters: parameters.pcm_discharge_flow,
            lambda parameters: parameters.pcm_charge_flow,
        ],
        tuning=lambda parameters: parameters.module1_flow_tuning,
    )

    pcm_module2_flow_controller = PcmControllers.flow_branch(
        actuator=lambda control_values: control_values.pcm_flowcontrol_module2.setpoint,
        measurement=lambda sensor_values: sensor_values.pcm_flow_module2.flow,
        target=[
            lambda parameters: parameters.pcm_discharge_flow,
            lambda parameters: parameters.pcm_charge_flow,
        ],
        tuning=lambda parameters: parameters.module2_flow_tuning,
    )

    pcm_module3_flow_controller = PcmControllers.flow_branch(
        actuator=lambda control_values: control_values.pcm_flowcontrol_module3.setpoint,
        measurement=lambda sensor_values: sensor_values.pcm_flow_module3.flow,
        target=[
            lambda parameters: parameters.pcm_discharge_flow,
            lambda parameters: parameters.pcm_charge_flow,
        ],
        tuning=lambda parameters: parameters.module3_flow_tuning,
    )

    pcm_module4_flow_controller = PcmControllers.flow_branch(
        actuator=lambda control_values: control_values.pcm_flowcontrol_module4.setpoint,
        measurement=lambda sensor_values: sensor_values.pcm_flow_module4.flow,
        target=[
            lambda parameters: parameters.pcm_discharge_flow,
            lambda parameters: parameters.pcm_charge_flow,
        ],
        tuning=lambda parameters: parameters.module4_flow_tuning,
    )

    pcm_pumps = PcmControllers.pumps(
        dutypoints=[lambda control_values: control_values.pcm_pump.dutypoint]
    )

    pcm_pump_flow_controller = PcmControllers.flow_pump(
        actuator=pcm_pumps,
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
    )

    pcm_flow_balance = PcmControllers.flow_balance(
        branches=[
            pcm_module1_flow_controller,
            pcm_module2_flow_controller,
            pcm_module3_flow_controller,
            pcm_module4_flow_controller,
        ],
        pump=pcm_pump_flow_controller,
    )

    pcm_module1_charge_controller = PcmControllers.pcm_charge(
        circuits=[
            (
                lambda sensor_values: sensor_values.pcm_heat_module1,
                PCM_MODULE1_PURGE_VOLUME,
            ),
            (
                lambda sensor_values: sensor_values.pcm_heat_module1_freshwater,
                PCM_MODULE1_FRESHWATER_PURGE_VOLUME,
            ),
        ],
        heating=lambda control_values: control_values.pcm_module1.on,
        heating_power=PCM_HEATING_ELEMENT_POWER,
        branch=pcm_module1_flow_controller,
    )

    pcm_module2_charge_controller = PcmControllers.pcm_charge(
        circuits=[
            (
                lambda sensor_values: sensor_values.pcm_heat_module2,
                PCM_MODULE_PURGE_VOLUME,
            )
        ],
        branch=pcm_module2_flow_controller,
    )

    pcm_module3_charge_controller = PcmControllers.pcm_charge(
        circuits=[
            (
                lambda sensor_values: sensor_values.pcm_heat_module3,
                PCM_MODULE_PURGE_VOLUME,
            )
        ],
        branch=pcm_module3_flow_controller,
    )

    pcm_module4_charge_controller = PcmControllers.pcm_charge(
        circuits=[
            (
                lambda sensor_values: sensor_values.pcm_heat_module4,
                PCM_MODULE_PURGE_VOLUME,
            )
        ],
        branch=pcm_module4_flow_controller,
    )

    def __init__(
        self,
        parameters: PcmParameters,
        time_fn: Callable[[], datetime],
        starting_values: PcmControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else PcmControlValues.initial(self._time())
        )
        self._applying_idle = starting_values is not None
        self._mode_entered_at: datetime | None = None
        self._module_last_active: dict[PcmChargeController, datetime] = {}
        self._dropped_modules: set[PcmChargeController] = set()
        self._charging_retry_until: datetime | None = None
        self._supplying_retry_until: datetime | None = None

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the starting values.
        self._state: str = _PcmStateMachine.idle.value
        self._state_machine = _PcmStateMachine(model=self, state_field="_state")
        self._build_controllers()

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
        if self._applying_idle:
            self._state_machine.apply_idle(sensor_values)
            self._applying_idle = False

        if self.mode.is_charging:
            self._update_dropped_modules(
                PcmChargingState.CHARGING, PcmChargeStatus.FULL
            )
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
        if self.mode.is_charging:
            self._control_charging_flows(sensor_values)
        elif self.mode.is_supplying:
            self._control_flow_balance(sensor_values)

        self.pcm_module1_charge_controller.step(sensor_values)
        self.pcm_module2_charge_controller.step(sensor_values)
        self.pcm_module3_charge_controller.step(sensor_values)
        self.pcm_module4_charge_controller.step(sensor_values)

        return PcmControllerState.from_controllers(
            self,
            parameters=self._parameters,
            control_mode=self.mode,
        )

    def _modules(
        self,
    ) -> list[PcmChargeController]:
        return [
            self.pcm_module1_charge_controller,
            self.pcm_module2_charge_controller,
            self.pcm_module3_charge_controller,
            self.pcm_module4_charge_controller,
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
        for module in self._modules():
            is_active = self._active(module, PcmChargeStatus.EMPTY)
            module.branch.set_active(is_active)
            module.branch.setpoint = (
                self.parameters.pcm_discharge_flow if is_active else 0.0
            )

    def _control_charging_flows(self, sensor_values: PcmSensorValues) -> None:
        for module in self._modules():
            is_active = self._active(module, PcmChargeStatus.FULL)
            module.branch.setpoint = (
                self._parameters.pcm_charge_flow if is_active else 0.0
            )
            module.branch.set_active(is_active)
            if is_active:
                module.branch.step(sensor_values)
            else:
                module.branch.write(Valve.CLOSED)

    def _disable_charging_flow_control(self, sensor_values: PcmSensorValues) -> None:
        for module in self._modules():
            module.branch.set_active(False)

    def _disable_flow_balancing(self, sensor_values: PcmSensorValues) -> None:
        self.pcm_flow_balance.disable()

    def _enable_flow_balancing(self, sensor_values: PcmSensorValues) -> None:
        for module in self._modules():
            module.branch.set_active(True)
        self.pcm_flow_balance.enable()

    def _control_flow_balance(self, sensor_values: PcmSensorValues) -> None:
        self.pcm_flow_balance.step(sensor_values)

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
        self.pcm_pumps.activate()

    def _deactivate_pump(self, sensor_values: PcmSensorValues) -> None:
        self.pcm_pumps.stop()


class PcmControllerState(ControlState[PcmControlValues, PcmParameters, PcmControlMode]):
    pcm_pump_flow_controller: Annotated[
        PidControllerValues, PcmControl.pcm_pump_flow_controller.values_field
    ]
    pcm_module1_charge_controller: Annotated[
        PcmChargeControllerValues,
        PcmControl.pcm_module1_charge_controller.values_field,
    ]
    pcm_module2_charge_controller: Annotated[
        PcmChargeControllerValues,
        PcmControl.pcm_module2_charge_controller.values_field,
    ]
    pcm_module3_charge_controller: Annotated[
        PcmChargeControllerValues,
        PcmControl.pcm_module3_charge_controller.values_field,
    ]
    pcm_module4_charge_controller: Annotated[
        PcmChargeControllerValues,
        PcmControl.pcm_module4_charge_controller.values_field,
    ]
    pcm_module1_flow_controller: Annotated[
        PidControllerValues, PcmControl.pcm_module1_flow_controller.values_field
    ]
    pcm_module2_flow_controller: Annotated[
        PidControllerValues, PcmControl.pcm_module2_flow_controller.values_field
    ]
    pcm_module3_flow_controller: Annotated[
        PidControllerValues, PcmControl.pcm_module3_flow_controller.values_field
    ]
    pcm_module4_flow_controller: Annotated[
        PidControllerValues, PcmControl.pcm_module4_flow_controller.values_field
    ]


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
