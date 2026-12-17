from collections.abc import Callable
from datetime import datetime

from thrs.classes.control import Control
from thrs.control.controllers import PidController
from thrs.control.modules.pvt.group import (
    PvtGroupControl,
    PvtGroupControllerState,
    PvtGroupControlValues,
    PvtGroupParameters,
    PvtGroupSensorValues,
)
from thrs.control.modules.pvt.io import PvtControlValues, PvtSensorValues
from thrs.control.modules.pvt.state import (
    PvtControllerState,
    PvtControlMode,
    PvtParameters,
)
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.units import Celsius, Ratio
from thrs.orchestration.module import ModuleDescription


def main_pvt_group_parameters(pvt_parameters: PvtParameters) -> PvtGroupParameters:
    return PvtGroupParameters(
        warmup_temperature=pvt_parameters.warmup_temperature,
        recovery_temperature=pvt_parameters.recovery_temperature,
        warmup_mix_tuning=pvt_parameters.main_fwd_mix_tuning,
        pump_tuning=pvt_parameters.main_fwd_pump_tuning,
        minimum_pump_dutypoint=pvt_parameters.main_fwd_minimum_pump_dutypoint,
        recovery_activation_string_temperature=pvt_parameters.recovery_activation_string_temperature,
        minimum_return_temperature=pvt_parameters.minimum_return_temperature,
    )


def aft_pvt_group_parameters(pvt_parameters: PvtParameters) -> PvtGroupParameters:
    return PvtGroupParameters(
        warmup_temperature=pvt_parameters.warmup_temperature,
        recovery_temperature=pvt_parameters.recovery_temperature,
        warmup_mix_tuning=pvt_parameters.main_aft_mix_tuning,
        pump_tuning=pvt_parameters.main_aft_pump_tuning,
        minimum_pump_dutypoint=pvt_parameters.main_aft_minimum_pump_dutypoint,
        recovery_activation_string_temperature=pvt_parameters.recovery_activation_string_temperature,
        minimum_return_temperature=pvt_parameters.minimum_return_temperature,
    )


def owners_pvt_group_parameters(pvt_parameters: PvtParameters) -> PvtGroupParameters:
    return PvtGroupParameters(
        warmup_temperature=pvt_parameters.warmup_temperature,
        recovery_temperature=pvt_parameters.recovery_temperature,
        warmup_mix_tuning=pvt_parameters.owners_mix_tuning,
        pump_tuning=pvt_parameters.owners_pump_tuning,
        minimum_pump_dutypoint=pvt_parameters.owners_minimum_pump_dutypoint,
        recovery_activation_string_temperature=pvt_parameters.recovery_activation_string_temperature,
        minimum_return_temperature=pvt_parameters.minimum_return_temperature,
    )


class PvtControl(
    Control[
        PvtSensorValues,
        PvtControlValues,
        PvtParameters,
        PvtControlMode,
        PvtControllerState,
    ]
):
    def __init__(
        self,
        parameters: PvtParameters,
        time_fn: Callable[[], datetime],
        starting_values: PvtControlValues | None = None,
    ) -> None:
        """Starts from `starting_values`, the values the plant has, or else the initial ones."""
        self._parameters = parameters
        self._time = time_fn
        self._current_values = (
            starting_values.model_copy(deep=True)
            if starting_values is not None
            else PvtControlValues.initial(self._time())
        )
        applying_idle = starting_values is not None

        self._heat_dump_controller = PidController[Ratio, Celsius](
            self._current_values.pvt_mix_exchanger.setpoint.value,
            lambda: self._parameters.maximum_supply_temperature,
            lambda: self._parameters.heat_dump_tuning,
            self._time,
            start_from=lambda: self._current_values.pvt_mix_exchanger.setpoint.value,
        )

        self._heat_dump_controller.enable()  # always enabled

        self._main_fwd_control = PvtGroupControl(
            main_pvt_group_parameters(parameters),
            initial_control_values=PvtGroupControlValues(
                pump=self._current_values.pvt_pump_main_fwd,
                mix=self._current_values.pvt_mix_main_fwd,
            ),
            time_fn=time_fn,
            applying_idle=applying_idle,
        )
        self._main_aft_control = PvtGroupControl(
            aft_pvt_group_parameters(parameters),
            initial_control_values=PvtGroupControlValues(
                pump=self._current_values.pvt_pump_main_aft,
                mix=self._current_values.pvt_mix_main_aft,
            ),
            time_fn=time_fn,
            applying_idle=applying_idle,
        )
        self._owners_control = PvtGroupControl(
            owners_pvt_group_parameters(parameters),
            initial_control_values=PvtGroupControlValues(
                pump=self._current_values.pvt_pump_owners,
                mix=self._current_values.pvt_mix_owners,
            ),
            time_fn=time_fn,
            applying_idle=applying_idle,
        )

    @property
    def parameters(self) -> PvtParameters:
        return self._parameters

    @property
    def mode(self) -> PvtControlMode:
        return PvtControlMode(
            fwd=self._main_fwd_control.mode,
            aft=self._main_aft_control.mode,
            owners=self._owners_control.mode,
        )

    def initial(self) -> tuple[PvtControlValues, PvtControllerState]:
        timestamp = self._time()
        return (
            PvtControlValues.initial(timestamp),
            PvtControllerState.initial(timestamp),
        )

    def update_parameters(self, parameters: PvtParameters) -> None:
        self._parameters = parameters
        self._main_fwd_control.update_parameters(main_pvt_group_parameters(parameters))
        self._main_aft_control.update_parameters(aft_pvt_group_parameters(parameters))
        self._owners_control.update_parameters(owners_pvt_group_parameters(parameters))

    def _control_heat_dump(self, sensor_values: PvtSensorValues) -> None:
        self._current_values.pvt_mix_exchanger.setpoint = Stamped(
            value=self._heat_dump_controller(
                sensor_values.pvt_temperature_supply.temperature.value
            ),
            timestamp=self._time(),
        )

    def _update_group_control_values(
        self,
        main_fwd_control_values: PvtGroupControlValues,
        main_aft_control_values: PvtGroupControlValues,
        owners_control_values: PvtGroupControlValues,
    ) -> None:
        self._current_values.pvt_pump_main_fwd = main_fwd_control_values.pump
        self._current_values.pvt_mix_main_fwd = main_fwd_control_values.mix

        self._current_values.pvt_pump_main_aft = main_aft_control_values.pump
        self._current_values.pvt_mix_main_aft = main_aft_control_values.mix

        self._current_values.pvt_pump_owners = owners_control_values.pump
        self._current_values.pvt_mix_owners = owners_control_values.mix

    def _control_groups(
        self, sensor_values: PvtSensorValues
    ) -> dict[str, PvtGroupControllerState]:
        main_fwd_control_values, main_fwd_controller_state = (
            self._main_fwd_control.control(
                PvtGroupSensorValues(
                    pump=sensor_values.pvt_pump_main_fwd,
                    temperature_supply=sensor_values.pvt_temperature_main_fwd_supply,
                    temperature_return=sensor_values.pvt_temperature_main_fwd_return,
                    pressure=sensor_values.pvt_pressure_main_fwd,
                    mix=sensor_values.pvt_mix_main_fwd,
                    max_temperature_strings=sensor_values.pvt_max_temperature_main_fwd_strings,
                )
            )
        )
        main_aft_control_values, main_aft_controller_state = (
            self._main_aft_control.control(
                PvtGroupSensorValues(
                    pump=sensor_values.pvt_pump_main_aft,
                    temperature_supply=sensor_values.pvt_temperature_main_aft_supply,
                    temperature_return=sensor_values.pvt_temperature_main_aft_return,
                    pressure=sensor_values.pvt_pressure_main_aft,
                    mix=sensor_values.pvt_mix_main_aft,
                    max_temperature_strings=sensor_values.pvt_max_temperature_main_aft_strings,
                )
            )
        )
        owners_control_values, owners_controller_state = self._owners_control.control(
            PvtGroupSensorValues(
                pump=sensor_values.pvt_pump_owners,
                temperature_supply=sensor_values.pvt_temperature_owners_supply,
                temperature_return=sensor_values.pvt_temperature_owners_return,
                pressure=sensor_values.pvt_pressure_owners,
                mix=sensor_values.pvt_mix_owners,
                max_temperature_strings=sensor_values.pvt_max_temperature_owners_strings,
            )
        )

        self._update_group_control_values(
            main_fwd_control_values, main_aft_control_values, owners_control_values
        )

        return {
            "pvt_main_fwd": main_fwd_controller_state,
            "pvt_main_aft": main_aft_controller_state,
            "pvt_owners": owners_controller_state,
        }

    def control(
        self, sensor_values: PvtSensorValues
    ) -> tuple[PvtControlValues, PvtControllerState]:
        self._control_heat_dump(sensor_values)

        pvt_group_state = self._control_groups(sensor_values)

        controller_state = PvtControllerState(
            pvt_heat_dump_controller=self._heat_dump_controller.values(),
            pvt_main_aft_warmup_mix_controller=pvt_group_state[
                "pvt_main_aft"
            ].pvt_group_warmup_mix_controller,
            pvt_main_aft_pump_controller=pvt_group_state[
                "pvt_main_aft"
            ].pvt_group_pump_controller,
            pvt_main_fwd_warmup_mix_controller=pvt_group_state[
                "pvt_main_fwd"
            ].pvt_group_warmup_mix_controller,
            pvt_main_fwd_pump_controller=pvt_group_state[
                "pvt_main_fwd"
            ].pvt_group_pump_controller,
            pvt_owners_warmup_mix_controller=pvt_group_state[
                "pvt_owners"
            ].pvt_group_warmup_mix_controller,
            pvt_owners_pump_controller=pvt_group_state[
                "pvt_owners"
            ].pvt_group_pump_controller,
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)


class PvtAlarms(BaseAlarms[PvtSensorValues, PvtControlValues, PvtControllerState]):
    pass


PVT_MODULE_DESCRIPTION = ModuleDescription(
    PvtSensorValues,
    PvtControlValues,
    PvtParameters,
    PvtControl,
    PvtControllerState,
    PvtAlarms,
)
