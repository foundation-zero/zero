from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, model_validator

from thrs.classes.control import Control
from thrs.control.controller_set import ControllerSet
from thrs.control.declarations import SubControlLinks
from thrs.control.modules.pvt.group import (
    PvtGroupControl,
    PvtGroupControllerState,
    PvtGroupControlMode,
    PvtGroupControlValues,
    PvtGroupParameters,
    PvtGroupSensorValues,
)
from thrs.control.modules.pvt.io import PvtControlValues, PvtSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import ThrsValues
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import Celsius, Dutypoint, Tuning
from thrs.orchestration.module import ModuleDescription


class PvtControlMode(ControlMode):
    aft: PvtGroupControlMode
    fwd: PvtGroupControlMode
    owners: PvtGroupControlMode


# The groups' own defaults, which pvt's Parameters for its groups share.
_GROUP_DEFAULTS = PvtGroupParameters()


class PvtParameters(ThrsValues):
    maximum_supply_temperature: Annotated[Celsius, Field(le=90)] = 80
    recovery_temperature: Celsius = _GROUP_DEFAULTS.recovery_temperature
    warmup_temperature: Celsius = _GROUP_DEFAULTS.warmup_temperature
    recovery_activation_string_temperature: Celsius = (
        _GROUP_DEFAULTS.recovery_activation_string_temperature
    )
    minimum_return_temperature: Celsius = _GROUP_DEFAULTS.minimum_return_temperature
    main_fwd_minimum_pump_dutypoint: Dutypoint = _GROUP_DEFAULTS.minimum_pump_dutypoint
    main_aft_minimum_pump_dutypoint: Dutypoint = _GROUP_DEFAULTS.minimum_pump_dutypoint
    owners_minimum_pump_dutypoint: Dutypoint = 0.4  # minimum dutypoint to ensure flow past temperature sensor in recovery mode (~10l/min)
    heat_dump_tuning: Tuning = (0.05, 0.001, 0.0)
    main_fwd_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    main_aft_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    owners_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    main_fwd_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning
    main_aft_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning
    owners_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning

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


class PvtControllers(ControllerSet[PvtSensorValues, PvtControlValues, PvtParameters]):
    """The pvt controllers, declared with the fields they link to.

    The groups' controllers are declared on the group, on its own fields; each
    group's PvtGroupLinks publishes them on pvt's.
    """


class PvtGroupLinks(
    SubControlLinks[
        PvtGroupSensorValues,
        PvtGroupControlValues,
        PvtGroupParameters,
        PvtSensorValues,
        PvtControlValues,
        PvtParameters,
    ]
):
    """The pvt fields a pvt group's controllers read, paired with the group's."""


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
        "PvtControllerState",
    ],
    PvtControllers,
):
    pvt_heat_dump_controller = PvtControllers.pid(
        measurement=lambda sensor_values: (
            sensor_values.pvt_temperature_supply.temperature
        ),
        actuator=lambda control_values: control_values.pvt_mix_exchanger.setpoint,
        target=lambda parameters: parameters.maximum_supply_temperature,
        tuning=lambda parameters: parameters.heat_dump_tuning,
    )

    pvt_main_fwd_group = PvtGroupLinks(
        sensor_values=[
            (
                lambda group: group.temperature_return,
                lambda pvt: pvt.pvt_temperature_main_fwd_return,
            ),
        ],
        control_values=[
            (lambda group: group.pump, lambda pvt: pvt.pvt_pump_main_fwd),
            (lambda group: group.mix, lambda pvt: pvt.pvt_mix_main_fwd),
        ],
        parameters=[
            (
                lambda group: group.warmup_temperature,
                lambda pvt: pvt.warmup_temperature,
            ),
            (
                lambda group: group.recovery_temperature,
                lambda pvt: pvt.recovery_temperature,
            ),
            (
                lambda group: group.warmup_mix_tuning,
                lambda pvt: pvt.main_fwd_mix_tuning,
            ),
            (lambda group: group.pump_tuning, lambda pvt: pvt.main_fwd_pump_tuning),
            (
                lambda group: group.minimum_pump_dutypoint,
                lambda pvt: pvt.main_fwd_minimum_pump_dutypoint,
            ),
        ],
    )

    pvt_main_aft_group = PvtGroupLinks(
        sensor_values=[
            (
                lambda group: group.temperature_return,
                lambda pvt: pvt.pvt_temperature_main_aft_return,
            ),
        ],
        control_values=[
            (lambda group: group.pump, lambda pvt: pvt.pvt_pump_main_aft),
            (lambda group: group.mix, lambda pvt: pvt.pvt_mix_main_aft),
        ],
        parameters=[
            (
                lambda group: group.warmup_temperature,
                lambda pvt: pvt.warmup_temperature,
            ),
            (
                lambda group: group.recovery_temperature,
                lambda pvt: pvt.recovery_temperature,
            ),
            (
                lambda group: group.warmup_mix_tuning,
                lambda pvt: pvt.main_aft_mix_tuning,
            ),
            (lambda group: group.pump_tuning, lambda pvt: pvt.main_aft_pump_tuning),
            (
                lambda group: group.minimum_pump_dutypoint,
                lambda pvt: pvt.main_aft_minimum_pump_dutypoint,
            ),
        ],
    )

    pvt_owners_group = PvtGroupLinks(
        sensor_values=[
            (
                lambda group: group.temperature_return,
                lambda pvt: pvt.pvt_temperature_owners_return,
            ),
        ],
        control_values=[
            (lambda group: group.pump, lambda pvt: pvt.pvt_pump_owners),
            (lambda group: group.mix, lambda pvt: pvt.pvt_mix_owners),
        ],
        parameters=[
            (
                lambda group: group.warmup_temperature,
                lambda pvt: pvt.warmup_temperature,
            ),
            (
                lambda group: group.recovery_temperature,
                lambda pvt: pvt.recovery_temperature,
            ),
            (lambda group: group.warmup_mix_tuning, lambda pvt: pvt.owners_mix_tuning),
            (lambda group: group.pump_tuning, lambda pvt: pvt.owners_pump_tuning),
            (
                lambda group: group.minimum_pump_dutypoint,
                lambda pvt: pvt.owners_minimum_pump_dutypoint,
            ),
        ],
    )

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

        self._build_controllers()
        self.pvt_heat_dump_controller.enable()  # always enabled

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
        self.pvt_heat_dump_controller.step(sensor_values)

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
    ) -> tuple[
        PvtGroupControllerState, PvtGroupControllerState, PvtGroupControllerState
    ]:
        main_fwd_control_values, main_fwd_controller_state = (
            self._main_fwd_control.control(sensor_values.pvt_main_fwd_group)
        )
        main_aft_control_values, main_aft_controller_state = (
            self._main_aft_control.control(sensor_values.pvt_main_aft_group)
        )
        owners_control_values, owners_controller_state = self._owners_control.control(
            sensor_values.pvt_owners_group
        )

        self._update_group_control_values(
            main_fwd_control_values, main_aft_control_values, owners_control_values
        )

        return (
            main_fwd_controller_state,
            main_aft_controller_state,
            owners_controller_state,
        )

    def control(
        self, sensor_values: PvtSensorValues
    ) -> tuple[PvtControlValues, PvtControllerState]:
        self._control_heat_dump(sensor_values)

        main_fwd, main_aft, owners = self._control_groups(sensor_values)

        controller_state = PvtControllerState.from_controllers(
            self,
            pvt_main_aft_warmup_mix_controller=main_aft.pvt_group_warmup_mix_controller,
            pvt_main_aft_pump_controller=main_aft.pvt_group_pump_controller,
            pvt_main_fwd_warmup_mix_controller=main_fwd.pvt_group_warmup_mix_controller,
            pvt_main_fwd_pump_controller=main_fwd.pvt_group_pump_controller,
            pvt_owners_warmup_mix_controller=owners.pvt_group_warmup_mix_controller,
            pvt_owners_pump_controller=owners.pvt_group_pump_controller,
            parameters=self._parameters,
            control_mode=self.mode,
        )

        return (self._current_values, controller_state)


class PvtControllerState(ControlState[PvtControlValues, PvtParameters, PvtControlMode]):
    pvt_heat_dump_controller: Annotated[
        PidControllerValues, PvtControl.pvt_heat_dump_controller.values_field
    ]
    pvt_main_aft_warmup_mix_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_main_aft_group.published(
            PvtGroupControl.pvt_group_warmup_mix_controller
        ),
    ]
    pvt_main_aft_pump_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_main_aft_group.published(
            PvtGroupControl.pvt_group_pump_controller
        ),
    ]
    pvt_main_fwd_warmup_mix_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_main_fwd_group.published(
            PvtGroupControl.pvt_group_warmup_mix_controller
        ),
    ]
    pvt_main_fwd_pump_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_main_fwd_group.published(
            PvtGroupControl.pvt_group_pump_controller
        ),
    ]
    pvt_owners_warmup_mix_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_owners_group.published(
            PvtGroupControl.pvt_group_warmup_mix_controller
        ),
    ]
    pvt_owners_pump_controller: Annotated[
        PidControllerValues,
        PvtControl.pvt_owners_group.published(
            PvtGroupControl.pvt_group_pump_controller
        ),
    ]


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
