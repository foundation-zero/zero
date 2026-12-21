from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
)
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms, Severity, alarm
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    LMin,
    PcsMode,
    Ratio,
    Tuning,
)
from thrs.orchestration.module import ModuleDescription


class ThrustersControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_warmup(self) -> bool:
        return self.mode == "warmup"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"


class ThrustersParameters(ThrsValues):
    maximum_supply_temperature: Celsius = 75
    cooling_temperature: Celsius = 38
    cooling_flow: LMin = 25
    recovery_temperature: Celsius = 65
    warmup_temperature: Celsius = 60
    thrusters_minimum_flow: LMin = 5
    thrusters_maximum_flow: LMin = 30
    pump_tuning: Tuning = (0.01, 0.001, 0)
    warmup_mix_tuning: Tuning = (-0.05, -0.001, 0)
    heat_dump_tuning: Tuning = (0.05, 0.01, 0)
    aft_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    fwd_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    aft_temperature_tuning: Tuning = (-0.01, -0.001, 0)
    fwd_temperature_tuning: Tuning = (-0.01, -0.001, 0)

    @model_validator(mode="after")
    def check_temperature_setpoints(self) -> Self:
        if self.maximum_supply_temperature < self.recovery_temperature:
            raise ValueError(
                "Maximum recovery temperature must be greater than recovery temperature"
            )
        if self.recovery_temperature < self.warmup_temperature:
            raise ValueError(
                "Recovery temperature must be greater than warmup temperature"
            )
        if self.warmup_temperature < self.cooling_temperature:
            raise ValueError(
                "Warmup temperature must be greater than cooling temperature"
            )
        return self


class ThrustersControllers(
    ControllerSet[
        ThrustersSensorValues,
        ThrustersControlValues,
        ThrustersParameters,
        ThrustersControlMode,
    ]
):
    """The thrusters controllers, declared with the fields they link to."""


RECOVERY_MIX_UPPER_BOUND: Ratio = 0.2
RECOVERY_MIX_LOWER_BOUND: Ratio = 0.05
_OVERHEAT_SUPPLY_TEMPERATURE: Celsius = 90
_SUPPLY_TEMPERATURE_ALARM: Celsius = 95
_MIN_FLOWING_RATE: LMin = 1e-2


class _ThrustersStateMachine(StateChart["ThrustersControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(
        initial=True,
        enter=[
            "_deactivate_pump",
            "_disable_flow_balancing",
            "_set_valves_to_recovery",
            "_disable_heat_dump",
            "_open_flowcontrol_valves",
            "_stop_warmup_mix",
        ],
        exit=["_activate_pump", "_enable_flow_balancing", "_enable_heat_dump"],
    )
    warmup = State(enter=["_set_valves_to_recovery", "_enable_warmup_mix"])
    recovery = State(
        enter=[
            "_set_valves_to_recovery",
            "_enable_warmup_mix",
            "_enable_recovery_temperature_controllers",
        ],
        exit="_disable_recovery_temperature_controllers",
    )
    cooling = State(
        enter=[
            "_stop_warmup_mix",
            "_set_valves_to_cooling",
            "_set_cooling_flow_setpoints",
        ]
    )
    cooldown = State(enter=["_stop_warmup_mix", "_set_cooldown_flow_setpoints"])

    check_overheat = cooling.from_(
        idle, warmup, recovery, cooldown, cooling, cond="_is_overheating"
    )
    check_pcs_mode = (
        warmup.from_(idle, cooldown, cond="_pcs_propulsion_hydrogeneration")
        | cooling.from_(idle, warmup, recovery, cooldown, cond="_pcs_maneuvering")
        | cooldown.from_(warmup, recovery, cooling, cond="_pcs_off")
        | idle.from_(cooldown, cond="_cooled_down and _pcs_off")
    )
    check_warmup_mix = recovery.from_(warmup, cond="_warmup_mix_open") | warmup.from_(
        recovery, cond="_warmup_mix_closed"
    )
    apply_idle = idle.to.itself()


class ThrustersControl(
    Control[
        ThrustersSensorValues,
        ThrustersControlValues,
        ThrustersParameters,
        ThrustersControlMode,
        "ThrustersControllerState",
    ],
    ThrustersControllers,
):
    thrusters_heat_dump_controller = ThrustersControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.thrusters_temperature_supply.temperature
        ),
        actuator=lambda control_values: control_values.thrusters_mix_exchanger.setpoint,
        target=lambda parameters, mode: (
            parameters.maximum_supply_temperature
            if mode.is_warmup or mode.is_recovery
            else parameters.cooling_temperature
        ),
        tuning=lambda parameters: parameters.heat_dump_tuning,
    )

    thrusters_warmup_mix_controller = ThrustersControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.thrusters_temperature_recovery.temperature
        ),
        actuator=lambda control_values: control_values.thrusters_mix_recovery.setpoint,
        target=lambda parameters: parameters.warmup_temperature,
        tuning=lambda parameters: parameters.warmup_mix_tuning,
    )

    thrusters_aft_flow_controller = ThrustersControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.thrusters_flowcontrol_aft.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.thrusters_flow_aft.flow,
        target=[
            lambda parameters: parameters.thrusters_minimum_flow,
            lambda parameters: parameters.cooling_flow,
        ],
        tuning=lambda parameters: parameters.aft_flow_balance_tuning,
    )

    thrusters_fwd_flow_controller = ThrustersControllers.flow_branch(
        actuator=lambda control_values: (
            control_values.thrusters_flowcontrol_fwd.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.thrusters_flow_fwd.flow,
        target=[
            lambda parameters: parameters.thrusters_minimum_flow,
            lambda parameters: parameters.cooling_flow,
        ],
        tuning=lambda parameters: parameters.fwd_flow_balance_tuning,
    )

    thrusters_pumps = ThrustersControllers.pumps(
        dutypoints=[
            lambda control_values: control_values.thrusters_pump1.dutypoint,
            lambda control_values: control_values.thrusters_pump2.dutypoint,
        ]
    )

    thrusters_pump_controller = ThrustersControllers.flow_pump(
        actuator=thrusters_pumps,
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
    )

    thrusters_aft_recovery_temperature_controller = ThrustersControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.thrusters_temperature_aft.temperature
        ),
        actuator=thrusters_aft_flow_controller,
        target=lambda parameters: parameters.recovery_temperature,
        tuning=lambda parameters: parameters.aft_temperature_tuning,
        output_limits=(
            lambda parameters: parameters.thrusters_minimum_flow,
            lambda parameters: parameters.thrusters_maximum_flow,
        ),
    )

    thrusters_fwd_recovery_temperature_controller = ThrustersControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.thrusters_temperature_fwd.temperature
        ),
        actuator=thrusters_fwd_flow_controller,
        target=lambda parameters: parameters.recovery_temperature,
        tuning=lambda parameters: parameters.fwd_temperature_tuning,
        output_limits=(
            lambda parameters: parameters.thrusters_minimum_flow,
            lambda parameters: parameters.thrusters_maximum_flow,
        ),
    )

    thrusters_flow_balance = ThrustersControllers.flow_balance(
        branches=[thrusters_aft_flow_controller, thrusters_fwd_flow_controller],
        pump=thrusters_pump_controller,
    )

    _parameters: ThrustersParameters

    def __init__(
        self,
        parameters: ThrustersParameters,
        time_fn: Callable[[], datetime],
        starting_values: ThrustersControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time: Callable[[], datetime] = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else ThrustersControlValues.initial(self._time())
        )
        self._applying_idle = starting_values is not None

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the starting values, and _deactivate_pump needs an active pump.
        self._state: str = _ThrustersStateMachine.idle.value
        self._state_machine = _ThrustersStateMachine(model=self, state_field="_state")
        self._build_controllers()

    @property
    def parameters(self) -> ThrustersParameters:
        return self._parameters

    def update_parameters(self, parameters: ThrustersParameters) -> None:
        self._parameters = parameters

    @property
    def mode(self) -> ThrustersControlMode:
        return ThrustersControlMode(mode=self._state)

    def initial(self) -> tuple[ThrustersControlValues, ThrustersControllerState]:
        timestamp = self._time()
        return (
            ThrustersControlValues.initial(timestamp),
            ThrustersControllerState.initial(timestamp),
        )

    def control(
        self, sensor_values: ThrustersSensorValues
    ) -> tuple[ThrustersControlValues, ThrustersControllerState]:
        self._state_machine.check_pcs_mode(sensor_values)
        self._state_machine.check_overheat(sensor_values)
        if self._applying_idle:
            self._state_machine.apply_idle(sensor_values)
            self._applying_idle = False
        self._control_heat_dump(sensor_values)

        # Recovery controls
        if self.mode.is_warmup or self.mode.is_recovery:
            self._control_warmup_mix(sensor_values)
            self._state_machine.check_warmup_mix(sensor_values)
        if self.mode.is_warmup:
            self._set_warmup_flow_setpoints(sensor_values)
        if self.mode.is_recovery:
            self._set_recovery_flow_setpoints(sensor_values)

        # Basic controls
        self._control_flow_balance(sensor_values)

        controller_state = ThrustersControllerState.from_controllers(
            self,
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)

    def _is_overheating(self, sensor_values: ThrustersSensorValues) -> bool:
        return (
            sensor_values.thrusters_temperature_supply.temperature.value is not None
            and sensor_values.thrusters_temperature_supply.temperature.value
            > _OVERHEAT_SUPPLY_TEMPERATURE
        )

    def _cooled_down(self, sensor_values: ThrustersSensorValues) -> bool:
        return (
            max(
                sensor_values.thrusters_temperature_fwd.temperature.value
                if sensor_values.thrusters_flow_fwd.flow.value > _MIN_FLOWING_RATE
                else 0,
                sensor_values.thrusters_temperature_aft.temperature.value
                if sensor_values.thrusters_flow_aft.flow.value > _MIN_FLOWING_RATE
                else 0,
            )
            < self._parameters.cooling_temperature
        )

    def _set_valves_to_cooling(self, sensor_values: ThrustersSensorValues) -> None:
        self._current_values.thrusters_switch_aft.setpoint = Stamped(
            value=Valve.SWITCH_A, timestamp=self._time()
        )
        self._current_values.thrusters_switch_fwd.setpoint = Stamped(
            value=Valve.SWITCH_A, timestamp=self._time()
        )
        self._current_values.thrusters_switch_recovery.setpoint = Stamped(
            value=Valve.CLOSED, timestamp=self._time()
        )

    def _set_valves_to_recovery(self, sensor_values: ThrustersSensorValues) -> None:
        self._current_values.thrusters_switch_aft.setpoint = Stamped(
            value=Valve.SWITCH_B, timestamp=self._time()
        )
        self._current_values.thrusters_switch_fwd.setpoint = Stamped(
            value=Valve.SWITCH_B, timestamp=self._time()
        )
        self._current_values.thrusters_switch_recovery.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _enable_flow_balancing(self, sensor_values: ThrustersSensorValues) -> None:
        self._set_active_branches(sensor_values)
        self.thrusters_flow_balance.enable()

    def _set_active_branches(self, sensor_values: ThrustersSensorValues) -> None:
        """Enables the flow branch of each active thruster, disables the others."""
        self.thrusters_aft_flow_controller.set_active(
            sensor_values.thrusters_thruster_aft.active.value
        )
        self.thrusters_fwd_flow_controller.set_active(
            sensor_values.thrusters_thruster_fwd.active.value
        )

    def _open_flowcontrol_valves(self, sensor_values: ThrustersSensorValues) -> None:
        self._current_values.thrusters_flowcontrol_aft.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )
        self._current_values.thrusters_flowcontrol_fwd.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _disable_flow_balancing(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_flow_balance.disable()

    def _enable_recovery_temperature_controllers(
        self, sensor_values: ThrustersSensorValues
    ) -> None:
        self.thrusters_aft_recovery_temperature_controller.enable()
        self.thrusters_fwd_recovery_temperature_controller.enable()

    def _disable_recovery_temperature_controllers(
        self, sensor_values: ThrustersSensorValues
    ) -> None:
        self.thrusters_aft_recovery_temperature_controller.disable()
        self.thrusters_fwd_recovery_temperature_controller.disable()

    def _enable_warmup_mix(self, sensor_values: ThrustersSensorValues) -> None:
        if not self.thrusters_warmup_mix_controller.enabled():
            self.thrusters_warmup_mix_controller.enable()

    def _stop_warmup_mix(self, sensor_values: ThrustersSensorValues) -> None:
        if self.thrusters_warmup_mix_controller.enabled():
            self.thrusters_warmup_mix_controller.disable()
        self._current_values.thrusters_mix_recovery.setpoint = Stamped(
            value=Valve.MIXING_B_TO_AB, timestamp=self._time()
        )

    def _warmup_mix_open(self, sensor_values: ThrustersSensorValues) -> bool:
        return (
            self._current_values.thrusters_mix_recovery.setpoint.value
            > RECOVERY_MIX_UPPER_BOUND
        )

    def _warmup_mix_closed(self, sensor_values: ThrustersSensorValues) -> bool:
        return (
            self._current_values.thrusters_mix_recovery.setpoint.value
            < RECOVERY_MIX_LOWER_BOUND
        )

    def _set_recovery_temperature(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_flow_balance.set_setpoint(self._parameters.recovery_temperature)

    def _set_cooling_flow(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_flow_balance.set_setpoint(self._parameters.cooling_flow)

    def _enable_heat_dump(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_heat_dump_controller.enable()

    def _disable_heat_dump(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_heat_dump_controller.disable()

    def _control_warmup_mix(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_warmup_mix_controller.step(sensor_values)

    def _control_heat_dump(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_heat_dump_controller.step(sensor_values)

    def _set_recovery_flow_setpoints(
        self, sensor_values: ThrustersSensorValues
    ) -> None:
        self._set_active_branches(sensor_values)

        if sensor_values.thrusters_thruster_aft.active.value:
            self.thrusters_aft_recovery_temperature_controller.step(sensor_values)
        else:
            self.thrusters_aft_flow_controller.setpoint = 0
        if sensor_values.thrusters_thruster_fwd.active.value:
            self.thrusters_fwd_recovery_temperature_controller.step(sensor_values)
        else:
            self.thrusters_fwd_flow_controller.setpoint = 0

    def _set_warmup_flow_setpoints(self, sensor_values: ThrustersSensorValues) -> None:
        self._set_active_branches(sensor_values)
        aft_active = sensor_values.thrusters_thruster_aft.active.value
        fwd_active = sensor_values.thrusters_thruster_fwd.active.value
        minimum_flow = self._parameters.thrusters_minimum_flow
        self.thrusters_aft_flow_controller.setpoint = minimum_flow if aft_active else 0
        self.thrusters_fwd_flow_controller.setpoint = minimum_flow if fwd_active else 0

    def _set_cooling_flow_setpoints(self, sensor_values: ThrustersSensorValues) -> None:
        self._set_active_branches(sensor_values)
        self.thrusters_flow_balance.set_setpoint(self._parameters.cooling_flow)

    def _set_cooldown_flow_setpoints(
        self, sensor_values: ThrustersSensorValues
    ) -> None:
        # cool only the last used thrusters by not updating active valves
        self.thrusters_flow_balance.set_setpoint(self._parameters.cooling_flow)

    def _control_flow_balance(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_flow_balance.step(sensor_values)

    def _pcs_off(self, sensor_values: ThrustersSensorValues) -> bool:
        return sensor_values.thrusters_pcs.mode.value == PcsMode.OFF.value

    def _pcs_maneuvering(self, sensor_values: ThrustersSensorValues) -> bool:
        return sensor_values.thrusters_pcs.mode.value == PcsMode.MANEUVERING.value

    def _pcs_propulsion_hydrogeneration(
        self, sensor_values: ThrustersSensorValues
    ) -> bool:
        return sensor_values.thrusters_pcs.mode.value in {
            PcsMode.PROPULSION.value,
            PcsMode.REGENERATION.value,
        }

    def _activate_pump(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_pumps.activate()

    def _deactivate_pump(self, sensor_values: ThrustersSensorValues) -> None:
        self.thrusters_pumps.deactivate()


class ThrustersControllerState(
    ControlState[ThrustersControlValues, ThrustersParameters, ThrustersControlMode]
):
    thrusters_heat_dump_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_heat_dump_controller.values_field,
    ]
    thrusters_warmup_mix_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_warmup_mix_controller.values_field,
    ]
    thrusters_pump_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_pump_controller.values_field,
    ]
    thrusters_aft_recovery_temperature_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_aft_recovery_temperature_controller.values_field,
    ]
    thrusters_fwd_recovery_temperature_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_fwd_recovery_temperature_controller.values_field,
    ]
    thrusters_aft_flow_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_aft_flow_controller.values_field,
    ]
    thrusters_fwd_flow_controller: Annotated[
        PidControllerValues,
        ThrustersControl.thrusters_fwd_flow_controller.values_field,
    ]


class ThrustersAlarms(
    BaseAlarms[ThrustersSensorValues, ThrustersControlValues, ThrustersControllerState]
):
    @alarm("Overheating alarm", severity=Severity.ALARM)
    def check_overheating(
        self,
        sensor_values: ThrustersSensorValues,
        control_values: ThrustersControlValues,
        controller_state: ThrustersControllerState,
    ) -> str | None:
        if (
            sensor_values.thrusters_temperature_supply.temperature.value
            > _SUPPLY_TEMPERATURE_ALARM
        ):
            return f"Thrusters supply temperature above {_SUPPLY_TEMPERATURE_ALARM} °C"
        return None


THRUSTERS_MODULE_DESCRIPTION = ModuleDescription(
    ThrustersSensorValues,
    ThrustersControlValues,
    ThrustersParameters,
    ThrustersControl,
    ThrustersControllerState,
    ThrustersAlarms,
)
