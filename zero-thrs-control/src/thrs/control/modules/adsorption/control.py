from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import model_validator
from statemachine import State, StateChart

from thrs.classes.control import Control
from thrs.control.controllers import PidController
from thrs.control.modules.adsorption.io import (
    AdsorptionControlValues,
    AdsorptionSensorValues,
)
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues, component_meta
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    AdsorptionChillerMode,
    Celsius,
    FreeCoolingMode,
    Ratio,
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


class AdsorptionControllerState(
    ControlState[AdsorptionControlValues, AdsorptionParameters, AdsorptionControlMode]
):
    adsorption_hot_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    adsorption_recovery_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    adsorption_waste_cooling_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]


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
        AdsorptionControllerState,
    ]
):
    def __init__(
        self,
        parameters: AdsorptionParameters,
        time_fn: Callable[[], datetime],
    ) -> None:
        self._parameters = parameters
        self._time = time_fn
        self._current_values = AdsorptionControlValues.initial(self._time())

        # Starting with a mode set skips idle's enter actions: the first outputs are
        # the initial control values.
        self._state: str = _AdsorptionStateMachine.idle.value
        self._state_machine = _AdsorptionStateMachine(model=self, state_field="_state")
        self._hot_mix_controller = PidController[Ratio, Celsius](
            self._current_values.adsorption_mix_hot.setpoint.value,
            lambda: self._parameters.hot_supply_temperature_setpoint,
            lambda: self._parameters.hot_mix_tuning,
            self._time,
        )

        self._recovery_controller = PidController[Ratio, Celsius](
            self._current_values.adsorption_flowcontrol_waste.setpoint.value,
            lambda: self._parameters.waste_recovery_temperature_setpoint,
            lambda: self._parameters.recovery_tuning,
            self._time,
        )

        self._waste_cooling_controller = PidController[Ratio, Celsius](
            self._current_values.adsorption_mix_waste.setpoint.value,
            lambda: self._parameters.waste_cooling_temperature_setpoint,
            lambda: self._parameters.waste_cooling_tuning,
            self._time,
        )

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
        self._current_values.adsorption_mix_hot.setpoint = Stamped(
            value=(
                self._hot_mix_controller(
                    sensor_values.adsorption_temperature_hot_supply.temperature.value
                )
            ),
            timestamp=self._time(),
        )
        self._current_values.adsorption_mix_waste.setpoint = Stamped(
            value=(
                self._waste_cooling_controller(
                    sensor_values.adsorption_chiller.temperature_waste_in.value
                )
            ),
            timestamp=self._time(),
        )
        self._current_values.adsorption_flowcontrol_waste.setpoint = Stamped(
            value=(
                self._recovery_controller(
                    sensor_values.adsorption_chiller.temperature_waste_out.value
                )
            ),
            timestamp=self._time(),
        )

        return AdsorptionControllerState(
            adsorption_hot_mix_controller=self._hot_mix_controller.values(),
            adsorption_recovery_controller=self._recovery_controller.values(),
            adsorption_waste_cooling_controller=self._waste_cooling_controller.values(),
            parameters=self._parameters,
            control_mode=self.mode,
        )

    def _chiller_operating(self, sensor_values: AdsorptionSensorValues) -> bool:
        return sensor_values.adsorption_chiller.operating.value

    def _chiller_free_cooling(self, sensor_values: AdsorptionSensorValues) -> bool:
        return sensor_values.adsorption_chiller.free_cooling.value

    def _disable_hot_mix(self) -> None:
        self._hot_mix_controller.disable()

    def _disable_recovery_mix(self) -> None:
        self._recovery_controller.disable()

    def _disable_temperature_controllers(
        self, sensor_values: AdsorptionSensorValues
    ) -> None:
        self._hot_mix_controller.disable()
        self._recovery_controller.disable()
        self._waste_cooling_controller.disable()

    def _enable_temperature_controllers(
        self, sensor_values: AdsorptionSensorValues
    ) -> None:
        self._hot_mix_controller.enable()
        self._recovery_controller.enable()
        self._waste_cooling_controller.enable()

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
