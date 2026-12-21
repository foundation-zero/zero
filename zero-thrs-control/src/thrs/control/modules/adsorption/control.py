from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.modules.adsorption.io import (
    AdsorptionControlValues,
    AdsorptionSensorValues,
)
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    AdsorptionChillerMode,
    Celsius,
    FreeCoolingMode,
    Tuning,
)
from thrs.orchestration.module import ModuleDescription


class AdsorptionControlMode(ControlMode):
    mode: str


class AdsorptionParameters(ThrsValues):
    chiller_enabled: bool = True
    waste_cooling_temperature_setpoint: Celsius = 35.0
    waste_recovery_temperature_setpoint: Celsius = 34.0
    hot_supply_temperature_setpoint: Celsius = 60.0
    adsorption_cooling_setpoint: Celsius = 17.0
    adsorption_hot_minimum: Celsius = 50.0
    adsorption_hot_trigger: Celsius = 55.0
    adsorption_cold_minimum: Celsius = 10.0
    adsorption_cold_trigger: Celsius = 17.0
    hot_mix_tuning: Tuning = (0.05, 0.001, 0)
    recovery_tuning: Tuning = (0.05, 0.001, 0)
    waste_cooling_tuning: Tuning = (0.05, 0.01, 0)
    free_cooling_enabled: bool = False

    @model_validator(mode="after")
    def check_temperature_setpoints(self) -> Self:
        if self.adsorption_hot_trigger <= self.adsorption_hot_minimum:
            raise ValueError(
                "Hot trigger temperature must be greater than hot minimum temperature"
            )
        if self.adsorption_cold_trigger <= self.adsorption_cold_minimum:
            raise ValueError(
                "Cold trigger temperature must be greater than cold minimum temperature"
            )
        return self


class AdsorptionControllers(
    ControllerSet[AdsorptionSensorValues, AdsorptionControlValues, AdsorptionParameters]
):
    """The adsorption controllers, declared with the fields they link to."""


class _AdsorptionStateMachine(StateChart["AdsorptionControl"]):
    """Each event takes the first of its transitions whose condition holds.

    The adsorption unit decides when it runs, so the modes follow the chiller's
    reported state.
    """

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True, enter="_disable_temperature_controllers")
    cooling = State(enter="_enable_temperature_controllers")
    free_cooling = State(
        enter=[
            "_open_recovery_mix",
            "_disable_recovery_mix",
            "_set_free_cooling_setpoint",
            "_disable_hot_mix",
        ]
    )

    # TODO: check if we need to add error conditions
    check_adsorption_status = cooling.from_(
        idle, free_cooling, cond="_chiller_operating and not _chiller_free_cooling"
    ) | idle.from_(cooling, free_cooling, cond="not _chiller_operating")
    check_free_cooling = free_cooling.from_(
        idle, cooling, cond="_chiller_operating and _chiller_free_cooling"
    )


class AdsorptionControl(
    Control[
        AdsorptionSensorValues,
        AdsorptionControlValues,
        AdsorptionParameters,
        AdsorptionControlMode,
        "AdsorptionControllerState",
    ],
    AdsorptionControllers,
):
    adsorption_hot_mix_controller = AdsorptionControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.adsorption_temperature_hot_supply.temperature
        ),
        actuator=lambda control_values: control_values.adsorption_mix_hot.setpoint,
        target=lambda parameters: parameters.hot_supply_temperature_setpoint,
        tuning=lambda parameters: parameters.hot_mix_tuning,
    )

    adsorption_recovery_controller = AdsorptionControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.adsorption_chiller.temperature_waste_out
        ),
        actuator=lambda control_values: (
            control_values.adsorption_flowcontrol_waste.setpoint
        ),
        target=lambda parameters: parameters.waste_recovery_temperature_setpoint,
        tuning=lambda parameters: parameters.recovery_tuning,
    )

    adsorption_waste_cooling_controller = AdsorptionControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.adsorption_chiller.temperature_waste_in
        ),
        actuator=lambda control_values: control_values.adsorption_mix_waste.setpoint,
        target=lambda parameters: parameters.waste_cooling_temperature_setpoint,
        tuning=lambda parameters: parameters.waste_cooling_tuning,
    )

    def __init__(
        self,
        parameters: AdsorptionParameters,
        time_fn: Callable[[], datetime],
        starting_values: AdsorptionControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else AdsorptionControlValues.initial(self._time())
        )

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the starting values. Idle only disables the controllers, which start
        # disabled.
        self._state: str = _AdsorptionStateMachine.idle.value
        self._state_machine = _AdsorptionStateMachine(model=self, state_field="_state")
        self._build_controllers()

    @property
    def parameters(self) -> AdsorptionParameters:
        return self._parameters

    def update_parameters(self, parameters: AdsorptionParameters) -> None:
        self._parameters = parameters

    @property
    def mode(self) -> AdsorptionControlMode:
        return AdsorptionControlMode(mode=self._state)

    def initial(self) -> tuple[AdsorptionControlValues, AdsorptionControllerState]:
        timestamp = self._time()
        return (
            AdsorptionControlValues.initial(timestamp),
            AdsorptionControllerState.initial(timestamp),
        )

    def control(
        self, sensor_values: AdsorptionSensorValues
    ) -> tuple[AdsorptionControlValues, AdsorptionControllerState]:
        self._update_adsorption_inputs(sensor_values)
        self._state_machine.check_adsorption_status(sensor_values)
        controller_state = self._control_temperature_controllers(sensor_values)

        return (self._current_values, controller_state)

    def _control_temperature_controllers(
        self, sensor_values: AdsorptionSensorValues
    ) -> AdsorptionControllerState:
        self.adsorption_hot_mix_controller.step(sensor_values)
        self.adsorption_waste_cooling_controller.step(sensor_values)
        self.adsorption_recovery_controller.step(sensor_values)

        return AdsorptionControllerState.from_controllers(
            self,
            parameters=self._parameters,
            control_mode=self.mode,
        )

    def _chiller_operating(self, sensor_values: AdsorptionSensorValues) -> bool:
        return sensor_values.adsorption_chiller.operating.value

    def _chiller_free_cooling(self, sensor_values: AdsorptionSensorValues) -> bool:
        return sensor_values.adsorption_chiller.free_cooling.value

    def _disable_hot_mix(self) -> None:
        self.adsorption_hot_mix_controller.disable()

    def _disable_recovery_mix(self) -> None:
        self.adsorption_recovery_controller.disable()

    def _disable_temperature_controllers(
        self, sensor_values: AdsorptionSensorValues
    ) -> None:
        self.adsorption_hot_mix_controller.disable()
        self.adsorption_recovery_controller.disable()
        self.adsorption_waste_cooling_controller.disable()

    def _enable_temperature_controllers(
        self, sensor_values: AdsorptionSensorValues
    ) -> None:
        self.adsorption_hot_mix_controller.enable()
        self.adsorption_recovery_controller.enable()
        self.adsorption_waste_cooling_controller.enable()

    def _set_free_cooling_setpoint(self) -> None:
        self._current_values.adsorption_chiller.cooling_setpoint = Stamped(
            value=self._parameters.adsorption_cooling_setpoint,  # TODO: should we set seawater temp = cooling setpoint?
            timestamp=self._time(),
        )

    def _open_recovery_mix(self) -> None:
        self._current_values.adsorption_flowcontrol_waste.setpoint = Stamped(
            value=Valve.OPEN, timestamp=self._time()
        )

    def _update_adsorption_inputs(self, sensor_values: AdsorptionSensorValues) -> None:
        self._current_values.adsorption_chiller.enable = Stamped(
            value=self._parameters.chiller_enabled, timestamp=self._time()
        )

        self._current_values.adsorption_chiller.mode = Stamped(
            value=AdsorptionChillerMode.ON, timestamp=self._time()
        )

        self._current_values.adsorption_chiller.free_cooling_mode = Stamped(
            value=FreeCoolingMode.AUTO
            if self._parameters.free_cooling_enabled
            else FreeCoolingMode.OFF,
            timestamp=self._time(),
        )

        self._current_values.adsorption_chiller.available_seawater_temperature = Stamped(
            value=sensor_values.adsorption_available_seawater_temperature.temperature.value,
            timestamp=self._time(),
        )

        self._current_values.adsorption_chiller.available_hot_temperature = Stamped(
            value=sensor_values.adsorption_available_hot_temperature.temperature.value,
            timestamp=self._time(),
        )

        self._current_values.adsorption_chiller.available_cold_temperature = Stamped(
            value=sensor_values.adsorption_available_cold_temperature.temperature.value,
            timestamp=self._time(),
        )
        self._current_values.adsorption_chiller.cold_minimum = Stamped(
            value=self._parameters.adsorption_cold_minimum, timestamp=self._time()
        )

        self._current_values.adsorption_chiller.cold_hysteresis = Stamped(
            value=self._parameters.adsorption_cold_trigger
            - self._parameters.adsorption_cold_minimum,
            timestamp=self._time(),
        )
        self._current_values.adsorption_chiller.hot_minimum = Stamped(
            value=self._parameters.adsorption_hot_minimum, timestamp=self._time()
        )
        self._current_values.adsorption_chiller.hot_hysteresis = Stamped(
            value=self._parameters.adsorption_hot_trigger
            - self._parameters.adsorption_hot_minimum,
            timestamp=self._time(),
        )


class AdsorptionControllerState(
    ControlState[AdsorptionControlValues, AdsorptionParameters, AdsorptionControlMode]
):
    adsorption_hot_mix_controller: Annotated[
        PidControllerValues,
        AdsorptionControl.adsorption_hot_mix_controller.values_field,
    ]
    adsorption_recovery_controller: Annotated[
        PidControllerValues,
        AdsorptionControl.adsorption_recovery_controller.values_field,
    ]
    adsorption_waste_cooling_controller: Annotated[
        PidControllerValues,
        AdsorptionControl.adsorption_waste_cooling_controller.values_field,
    ]


class AdsorptionAlarms(
    BaseAlarms[
        AdsorptionSensorValues, AdsorptionControlValues, AdsorptionControllerState
    ]
):
    pass


ADSORPTION_MODULE_DESCRIPTION = ModuleDescription(
    AdsorptionSensorValues,
    AdsorptionControlValues,
    AdsorptionParameters,
    AdsorptionControl,
    AdsorptionControllerState,
    AdsorptionAlarms,
)
