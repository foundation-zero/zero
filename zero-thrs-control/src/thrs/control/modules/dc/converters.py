from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Annotated

from pydantic import Field
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.declarations import Computed
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions import control, sensor
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    Celsius,
    LMin,
    Seconds,
    Tuning,
    ValvePosition,
)

MINIMUM_BRANCH_FLOW: LMin = 1e-2


class ConvertersControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"


class ConvertersParameters(ThrsValues):
    converter_warmup_temperature: Annotated[
        Celsius,
        Field(
            description="Setpoint of the group mix valve PID, on the hottest return temperature of the converters with flow"
        ),
    ] = 55
    converter_flow_setpoint: Annotated[
        LMin, Field(description="Water flow through each open branch")
    ] = 5
    warmup_mix_tuning: Tuning = (-0.01, -0.001, -0.01)
    pump_tuning: Tuning = (0.01, 0.001, 0)
    idle_mix_position: Annotated[
        ValvePosition,
        Field(
            description="Mix valve position while no converter runs or is in its run-on"
        ),
    ] = 0.2
    run_on: Annotated[
        Seconds,
        Field(description="How long a converter keeps its flow after it stops"),
    ] = 60


class ConvertersSensorValues(ThrsValues):
    pump: sensor.Pump
    temperature_supply: sensor.TemperatureSensor
    temperature_return: sensor.TemperatureSensor
    pressure: sensor.PressureSensor
    mix: sensor.Valve
    flows: list[sensor.FlowSensor]
    switches: list[sensor.Valve]
    converters: list[sensor.Brightloop | sensor.Ugrid]
    converter_return_temperatures: list[sensor.TemperatureSensor]

    @property
    def max_return_temperature_active_components(
        self,
    ) -> sensor.CalculatedTemperature:
        """The hottest return temperature of the branches with flow, None without any."""
        return sensor.CalculatedTemperature(
            temperature=Stamped.combine(
                *(
                    reading.temperature
                    for reading in self.converter_return_temperatures
                ),
                *(reading.flow for reading in self.flows),
                value=max(
                    (
                        temperature_sensor.temperature.value
                        for temperature_sensor, flow_sensor in zip(
                            self.converter_return_temperatures, self.flows, strict=False
                        )
                        if flow_sensor.flow.value > MINIMUM_BRANCH_FLOW
                    ),
                    default=None,
                ),
            )
        )

    @property
    def total_flow(self) -> sensor.CalculatedFlow:
        """The sum of the group's flows, stamped with the oldest of them."""
        return sensor.CalculatedFlow.from_sensors(self.flows)


class ConvertersControlValues(ThrsValues):
    pump: control.Pump
    mix: control.Valve
    switches: list[control.Valve]


class ConvertersControllers(
    ControllerSet[ConvertersSensorValues, ConvertersControlValues, ConvertersParameters]
):
    """A converter group's controllers, declared with the group's fields they link to."""


class _ConvertersStateMachine(StateChart["ConvertersControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True, enter="_deactivate_pump")
    recovery = State(
        enter=["_activate_pump", "_enable_controllers"],
        exit=["_disable_controllers", "_deactivate_pump"],
    )

    check_converters_cooled = recovery.from_(
        idle, cond="_any_converter_cooled"
    ) | idle.from_(recovery, cond="not _any_converter_cooled")
    apply_idle = idle.to.itself()


class ConvertersControl(
    Control[
        ConvertersSensorValues,
        ConvertersControlValues,
        ConvertersParameters,
        ConvertersControlMode,
        "ConvertersControllerState",
    ],
    ConvertersControllers,
):
    converters_pump_controller = ConvertersControllers.pid(
        measurement=lambda sensor_values: sensor_values.total_flow.flow,
        actuator=lambda control_values: control_values.pump.dutypoint,
        target=Computed(description="the converter flow setpoint for each open branch"),
        tuning=lambda parameters: parameters.pump_tuning,
        output_limits=(MINIMUM_PUMP_DUTYPOINT, 1),
    )

    converters_warmup_mix_controller = ConvertersControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.max_return_temperature_active_components.temperature
        ),
        actuator=lambda control_values: control_values.mix.setpoint,
        target=lambda parameters: parameters.converter_warmup_temperature,
        tuning=lambda parameters: parameters.warmup_mix_tuning,
    )

    def __init__(
        self,
        parameters: ConvertersParameters,
        time_fn: Callable[[], datetime],
        initial_control_values: ConvertersControlValues,
        applying_idle: bool,
    ) -> None:
        """`applying_idle` applies idle's outputs on a first tick that stays idle."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = initial_control_values
        self._applying_idle = applying_idle
        self._last_running: list[datetime | None] = [
            None for _ in initial_control_values.switches
        ]

        self._state: str = _ConvertersStateMachine.idle.value
        self._state_machine = _ConvertersStateMachine(model=self, state_field="_state")
        self._build_controllers()

    @property
    def parameters(self) -> ConvertersParameters:
        return self._parameters

    def update_parameters(self, parameters: ConvertersParameters) -> None:
        self._parameters = parameters

    @property
    def mode(self) -> ConvertersControlMode:
        return ConvertersControlMode(mode=self._state)

    def initial(self) -> tuple[ConvertersControlValues, ConvertersControllerState]:
        return (
            self._current_values,
            ConvertersControllerState.initial(self._time()),
        )

    def _enable_controllers(self) -> None:
        self.converters_pump_controller.enable()
        self.converters_warmup_mix_controller.enable()

    def _disable_controllers(self) -> None:
        self.converters_pump_controller.disable()
        self.converters_warmup_mix_controller.disable()

    def _activate_pump(self) -> None:
        self._current_values.pump.start(self._time())

    def _deactivate_pump(self) -> None:
        self._current_values.pump.stop(self._time())

    def _converter_cooled(self, last_running: datetime | None) -> bool:
        """A converter is cooled while it runs and for the run-on after it stops."""
        return last_running is not None and self._time() - last_running <= timedelta(
            seconds=self._parameters.run_on
        )

    def _any_converter_cooled(self) -> bool:
        return any(
            self._converter_cooled(last_running) for last_running in self._last_running
        )

    def _record_running(self, sensor_values: ConvertersSensorValues) -> None:
        self._last_running = [
            self._time() if converter.active.value else last_running
            for converter, last_running in zip(
                sensor_values.converters, self._last_running, strict=True
            )
        ]

    def control(
        self, sensor_values: ConvertersSensorValues
    ) -> tuple[ConvertersControlValues, ConvertersControllerState]:
        self._record_running(sensor_values)
        self._state_machine.check_converters_cooled()
        if self._applying_idle:
            self._state_machine.apply_idle()
            self._applying_idle = False
        if self.mode.is_idle:
            self._hold_mix_at_idle_position()
        else:
            self._control_warmup_mix(sensor_values)
            self._control_flow(sensor_values)
        self._control_switch_valves()

        return (
            self._current_values,
            ConvertersControllerState.from_controllers(
                self,
                parameters=self._parameters,
                control_mode=self.mode,
            ),
        )

    def _hold_mix_at_idle_position(self) -> None:
        self._current_values.mix.setpoint = Stamped(
            value=self._parameters.idle_mix_position, timestamp=self._time()
        )

    def _control_warmup_mix(self, sensor_values: ConvertersSensorValues) -> None:
        self.converters_warmup_mix_controller.step(sensor_values)

    def _control_flow(self, sensor_values: ConvertersSensorValues) -> None:
        # Control flow based on switch valves to prevent pumping against closed
        # valves, as well as having insufficient flow during the closing of valves
        # (when components are already inactive). Assuming possible flow is
        # approximately quadratic to valve opening.
        self.converters_pump_controller.setpoint = (
            self._parameters.converter_flow_setpoint
            * sum(switch.position_rel.value**2 for switch in sensor_values.switches)
        )

        self.converters_pump_controller.step(sensor_values)

    def _control_switch_valves(self) -> None:
        for switch, last_running in zip(
            self._current_values.switches, self._last_running, strict=True
        ):
            setpoint = (
                Valve.OPEN if self._converter_cooled(last_running) else Valve.CLOSED
            )
            if switch.setpoint.value != setpoint:
                switch.setpoint = Stamped(value=setpoint, timestamp=self._time())


class ConvertersControllerState(
    ControlState[ConvertersControlValues, ConvertersParameters, ConvertersControlMode]
):
    converters_pump_controller: Annotated[
        PidControllerValues,
        ConvertersControl.converters_pump_controller.values_field,
    ]
    converters_warmup_mix_controller: Annotated[
        PidControllerValues,
        ConvertersControl.converters_warmup_mix_controller.values_field,
    ]
