from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions import control, sensor
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import Celsius, Dutypoint, Ratio, Tuning

# The position of a PVT group's mix valve while the group is idle, and at start.
IDLE_MIX_POSITION: Ratio = 0.2

RECOVERY_MIX_UPPER_BOUND: Ratio = 0.2
RECOVERY_MIX_LOWER_BOUND: Ratio = 0.05


class PvtGroupSensorValues(ThrsValues):
    pump: sensor.Pump
    temperature_supply: sensor.TemperatureSensor
    temperature_return: sensor.TemperatureSensor
    pressure: sensor.PressureSensor
    mix: sensor.Valve
    string_temperatures: list[sensor.TemperatureSensor]

    @property
    def max_temperature_strings(self) -> sensor.CalculatedTemperature:
        """The hottest of the group's string temperatures."""
        return sensor.CalculatedTemperature.from_max_temperature(
            self.string_temperatures
        )


class PvtGroupControlValues(ThrsValues):
    pump: control.Pump
    mix: control.Valve


class PvtGroupParameters(ThrsValues):
    warmup_temperature: Celsius = 55
    recovery_temperature: Celsius = 70
    warmup_mix_tuning: Tuning = (-0.005, -0.001, 0.0)
    pump_tuning: Tuning = (-0.0005, -0.0001, -0.00001)
    minimum_pump_dutypoint: Dutypoint = 0.3  # minimum dutypoint to ensure flow past temperature sensor in recovery mode (~10l/min)
    recovery_activation_string_temperature: Celsius = 40
    minimum_return_temperature: Celsius = 40

    @model_validator(mode="after")
    def check_temperature_setpoints(self) -> Self:
        if self.recovery_temperature < self.warmup_temperature:
            raise ValueError(
                "Recovery temperature must be greater than warmup temperature"
            )
        if self.warmup_temperature < self.minimum_return_temperature:
            raise ValueError(
                "Warmup temperature must be greater than minimum return temperature"
            )
        return self


class PvtGroupControllers(
    ControllerSet[PvtGroupSensorValues, PvtGroupControlValues, PvtGroupParameters]
):
    """A pvt group's controllers, declared with the group's fields they link to."""


class PvtGroupControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"


class _PvtGroupStateMachine(StateChart["PvtGroupControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(
        initial=True,
        enter=["_set_mix_to_idle_position", "_disable_warmup_mix", "_deactivate_pump"],
        exit=["_enable_warmup_mix", "_activate_pump"],
    )
    warmup = State(enter="_set_pump_to_minimum_dutypoint")
    recovery = State(enter="_enable_pump_control", exit="_disable_pump_control")

    # Idle has stopped the pump, so only engaging on a group in recovery skips warmup.
    check_temperatures = (
        recovery.from_(idle, cond="_string_warm and _pump_running and not _mix_closed")
        | warmup.from_(idle, cond="_string_warm")
        | idle.from_(warmup, recovery, cond="_low_return_temperature")
    )
    check_mix = recovery.from_(warmup, cond="_mix_open") | warmup.from_(
        recovery, cond="_mix_closed"
    )
    apply_idle = idle.to.itself()


class PvtGroupControl(
    Control[
        PvtGroupSensorValues,
        PvtGroupControlValues,
        PvtGroupParameters,
        PvtGroupControlMode,
        "PvtGroupControllerState",
    ],
    PvtGroupControllers,
):
    pvt_group_warmup_mix_controller = PvtGroupControllers.pid(
        measurement=lambda sensor_values: sensor_values.temperature_return.temperature,
        actuator=lambda control_values: control_values.mix.setpoint,
        target=lambda parameters: parameters.warmup_temperature,
        tuning=lambda parameters: parameters.warmup_mix_tuning,
    )

    pvt_group_pump_controller = PvtGroupControllers.pid(
        measurement=lambda sensor_values: sensor_values.temperature_return.temperature,
        actuator=lambda control_values: control_values.pump.dutypoint,
        target=lambda parameters: parameters.recovery_temperature,
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(lambda parameters: parameters.minimum_pump_dutypoint, 1),
    )

    def __init__(
        self,
        parameters: PvtGroupParameters,
        time_fn: Callable[[], datetime],
        initial_control_values: PvtGroupControlValues,
        applying_idle: bool,
    ) -> None:
        """`applying_idle` applies idle's outputs on a first tick that stays idle."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = initial_control_values
        self._applying_idle = applying_idle

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the starting values.
        self._state: str = _PvtGroupStateMachine.idle.value
        self._state_machine = _PvtGroupStateMachine(model=self, state_field="_state")
        self._build_controllers()

    @property
    def parameters(self) -> PvtGroupParameters:
        return self._parameters

    @property
    def mode(self) -> PvtGroupControlMode:
        return PvtGroupControlMode(mode=self._state)

    def update_parameters(self, parameters: PvtGroupParameters) -> None:
        self._parameters = parameters

    def initial(self) -> tuple[PvtGroupControlValues, PvtGroupControllerState]:
        return (
            self._current_values,
            PvtGroupControllerState.initial(self._time()),
        )

    def _string_warm(self, sensor_values: PvtGroupSensorValues) -> bool:
        return (
            sensor_values.max_temperature_strings.temperature.value is not None
            and sensor_values.max_temperature_strings.temperature.value
            > self._parameters.recovery_activation_string_temperature
        )

    def _low_return_temperature(self, sensor_values: PvtGroupSensorValues) -> bool:
        return (
            sensor_values.temperature_return.temperature.value
            < self._parameters.minimum_return_temperature
        )

    def _pump_running(self) -> bool:
        return self._current_values.pump.on.value is True

    def _mix_open(self, sensor_values: PvtGroupSensorValues) -> bool:
        return self._current_values.mix.setpoint.value > RECOVERY_MIX_UPPER_BOUND

    def _mix_closed(self, sensor_values: PvtGroupSensorValues) -> bool:
        return self._current_values.mix.setpoint.value < RECOVERY_MIX_LOWER_BOUND

    def _set_mix_to_idle_position(self, sensor_values: PvtGroupSensorValues) -> None:
        self._current_values.mix.setpoint = Stamped(
            value=IDLE_MIX_POSITION, timestamp=self._time()
        )

    def _set_pump_to_minimum_dutypoint(
        self, sensor_values: PvtGroupSensorValues
    ) -> None:
        self._current_values.pump.dutypoint = Stamped(
            value=self._parameters.minimum_pump_dutypoint, timestamp=self._time()
        )

    def _enable_warmup_mix(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_warmup_mix_controller.enable()

    def _disable_warmup_mix(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_warmup_mix_controller.disable()

    def _enable_pump_control(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_pump_controller.enable()

    def _disable_pump_control(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_pump_controller.disable()

    def _activate_pump(self, sensor_values: PvtGroupSensorValues) -> None:
        self._current_values.pump.start(
            self._time(), self._parameters.minimum_pump_dutypoint
        )

    def _deactivate_pump(self, sensor_values: PvtGroupSensorValues) -> None:
        self._current_values.pump.stop(
            self._time(), self._parameters.minimum_pump_dutypoint
        )

    def control(
        self, sensor_values: PvtGroupSensorValues
    ) -> tuple[PvtGroupControlValues, PvtGroupControllerState]:
        self._state_machine.check_temperatures(sensor_values)
        if self._applying_idle:
            self._state_machine.apply_idle(sensor_values)
            self._applying_idle = False
        self._control_warmup_mix(sensor_values)
        self._state_machine.check_mix(sensor_values)
        self._control_pump(sensor_values)

        return (
            self._current_values,
            PvtGroupControllerState.from_controllers(
                self,
                parameters=self._parameters,
                control_mode=self.mode,
            ),
        )

    def _control_warmup_mix(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_warmup_mix_controller.step(sensor_values)

    def _control_pump(self, sensor_values: PvtGroupSensorValues) -> None:
        self.pvt_group_pump_controller.step(sensor_values)


class PvtGroupControllerState(
    ControlState[PvtGroupControlValues, PvtGroupParameters, PvtGroupControlMode]
):
    pvt_group_warmup_mix_controller: Annotated[
        PidControllerValues,
        PvtGroupControl.pvt_group_warmup_mix_controller.values_field,
    ]
    pvt_group_pump_controller: Annotated[
        PidControllerValues,
        PvtGroupControl.pvt_group_pump_controller.values_field,
    ]
