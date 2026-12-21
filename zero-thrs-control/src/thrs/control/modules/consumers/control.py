from collections.abc import Callable
from datetime import datetime
from typing import Annotated

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.modules.consumers.io import (
    ConsumersControlValues,
    ConsumersSensorValues,
)
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import FlowRatio, Tuning
from thrs.orchestration.module import ModuleDescription


class ConsumersControlMode(ControlMode):
    pass


class ConsumersParameters(ThrsValues):
    dhw_enabled: bool = True
    dhw_flow_ratio_setpoint: FlowRatio = 0.3
    adsorption_enabled: bool = True
    adsorption_flow_ratio_setpoint: FlowRatio = 0.3
    dhw_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    bypass_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    adsorption_flow_balance_tuning: Tuning = (0.01, 0.001, 0)


class ConsumersControllers(
    ControllerSet[ConsumersSensorValues, ConsumersControlValues, ConsumersParameters]
):
    """The consumers controllers, declared with the fields they link to."""


class ConsumersControl(
    Control[
        ConsumersSensorValues,
        ConsumersControlValues,
        ConsumersParameters,
        ConsumersControlMode,
        "ConsumersControllerState",
    ],
    ConsumersControllers,
):
    consumers_dhw_flow_controller = ConsumersControllers.distribution_branch(
        actuator=lambda control_values: (
            control_values.consumers_flowcontrol_dhw.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.consumers_flow_dhw.flow,
        ratio=lambda parameters: parameters.dhw_flow_ratio_setpoint,
        tuning=lambda parameters: parameters.dhw_flow_balance_tuning,
    )

    consumers_adsorption_flow_controller = ConsumersControllers.distribution_branch(
        actuator=lambda control_values: (
            control_values.consumers_flowcontrol_adsorption.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.consumers_flow_adsorption.flow,
        ratio=lambda parameters: parameters.adsorption_flow_ratio_setpoint,
        tuning=lambda parameters: parameters.adsorption_flow_balance_tuning,
    )

    consumers_bypass_flow_controller = ConsumersControllers.distribution_branch(
        actuator=lambda control_values: (
            control_values.consumers_flowcontrol_bypass.setpoint
        ),
        measurement=lambda sensor_values: sensor_values.consumers_flow_bypass.flow,
        ratio=None,
        tuning=lambda parameters: parameters.bypass_flow_balance_tuning,
    )

    consumers_flow_distribution = ConsumersControllers.flow_distribution(
        branches=[
            consumers_dhw_flow_controller,
            consumers_adsorption_flow_controller,
            consumers_bypass_flow_controller,
        ],
    )

    def __init__(
        self,
        parameters: ConsumersParameters,
        time_fn: Callable[[], datetime],
        starting_values: ConsumersControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else ConsumersControlValues.initial(self._time())
        )

        self._build_controllers()

    def initial(self) -> tuple[ConsumersControlValues, ConsumersControllerState]:
        timestamp = self._time()
        return (
            ConsumersControlValues.initial(timestamp),
            ConsumersControllerState.initial(timestamp),
        )

    def _control_flow_distribution(self, sensor_values: ConsumersSensorValues) -> None:
        self.consumers_dhw_flow_controller.set_active(self._parameters.dhw_enabled)
        self.consumers_adsorption_flow_controller.set_active(
            self._parameters.adsorption_enabled
        )
        # Bypass is always active
        self.consumers_bypass_flow_controller.set_active(True)

        self.consumers_flow_distribution.step(sensor_values)

    def _control_switch_valve(
        self,
        switch_valve: Valve,
        enabled: bool,
    ) -> None:
        if enabled:
            if switch_valve.setpoint.value != Valve.OPEN:
                switch_valve.setpoint = Stamped(
                    value=Valve.OPEN, timestamp=self._time()
                )
        elif not enabled and switch_valve.setpoint.value != Valve.CLOSED:
            switch_valve.setpoint = Stamped(value=Valve.CLOSED, timestamp=self._time())

    def control(
        self, sensor_values: ConsumersSensorValues
    ) -> tuple[ConsumersControlValues, ConsumersControllerState]:
        self._control_flow_distribution(sensor_values)

        self._control_switch_valve(
            self._current_values.consumers_switch_dhw,
            self._parameters.dhw_enabled,
        )
        self._control_switch_valve(
            self._current_values.consumers_switch_adsorption,
            self._parameters.adsorption_enabled,
        )

        controller_state = ConsumersControllerState.from_controllers(
            self,
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)

    @property
    def mode(self) -> ConsumersControlMode:
        return ConsumersControlMode()

    @property
    def parameters(self) -> ConsumersParameters:
        return self._parameters

    def update_parameters(self, parameters: ConsumersParameters) -> None:
        self._parameters = parameters


class ConsumersControllerState(
    ControlState[ConsumersControlValues, ConsumersParameters, ConsumersControlMode]
):
    consumers_dhw_flow_controller: Annotated[
        PidControllerValues,
        ConsumersControl.consumers_dhw_flow_controller.values_field,
    ]
    consumers_bypass_flow_controller: Annotated[
        PidControllerValues,
        ConsumersControl.consumers_bypass_flow_controller.values_field,
    ]
    consumers_adsorption_flow_controller: Annotated[
        PidControllerValues,
        ConsumersControl.consumers_adsorption_flow_controller.values_field,
    ]


class ConsumersAlarms(
    BaseAlarms[ConsumersSensorValues, ConsumersControlValues, ConsumersControllerState]
):
    pass


CONSUMERS_MODULE_DESCRIPTION = ModuleDescription(
    ConsumersSensorValues,
    ConsumersControlValues,
    ConsumersParameters,
    ConsumersControl,
    ConsumersControllerState,
    ConsumersAlarms,
)
