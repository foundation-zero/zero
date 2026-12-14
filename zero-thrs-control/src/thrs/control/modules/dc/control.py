from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Self

from pydantic import Field, model_validator

from thrs.classes.control import Control
from thrs.control.controllers import PidController
from thrs.control.modules.dc.converters import (
    ConvertersControl,
    ConvertersControllerState,
    ConvertersControlMode,
    ConvertersControlValues,
    ConvertersParameters,
)
from thrs.control.modules.dc.io import DcControlValues, DcSensorValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.alarms import BaseAlarms
from thrs.input_output.base import Stamped, ThrsValues, component_meta
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    Celsius,
    LMin,
    Ratio,
    Seconds,
    Tuning,
    ValvePosition,
)
from thrs.orchestration.module import ModuleDescription

MINIMUM_WARMUP_GAP: Celsius = 1


class DcControlMode(ControlMode):
    brightloops_aft: ConvertersControlMode
    brightloops_fwd: ConvertersControlMode
    ugrids: ConvertersControlMode


# The converter groups' own defaults, which dc's Parameters for its groups share.
_GROUP_DEFAULTS = ConvertersParameters()


class DcParameters(ThrsValues):
    maximum_supply_temperature: Annotated[
        Celsius,
        Field(
            description="Highest water temperature sent to the converter groups. Above it, the heat dump valve sends ring water through the seawater heat exchanger.",
            ge=40,
            le=65,
        ),
    ] = 63
    recovery_temperature: Annotated[
        Celsius,
        Field(
            description="Water temperature the recovery mix valve holds for the DHW heat exchanger. Below the maximum supply temperature, and the warmup temperature at least 1 K below it.",
            ge=40,
            le=65,
        ),
    ] = 60
    brightloop_flow_setpoint: Annotated[
        LMin,
        Field(
            description="Water flow through each open brightloop branch. The pump runs for this flow times the number of open switch valves.",
            ge=0,
            le=100,
        ),
    ] = _GROUP_DEFAULTS.converter_flow_setpoint
    ugrid_flow_setpoint: Annotated[
        LMin,
        Field(
            description="Water flow through each open µGrid branch. The pump runs for this flow times the number of open switch valves.",
            ge=0,
            le=100,
        ),
    ] = 15
    warmup_temperature: Annotated[
        Celsius,
        Field(
            description="The temperature at which a converter group releases its water to recovery. It is the setpoint of each group's mix valve PID, on the hottest return temperature of the group's converters with flow. Below it, the valve sends more of the group's own return water back to its converters so they warm up. Once the returns run above it, the valve is fully open to the ring. Keep it at least 1 K below the recovery temperature, or the group mix and recovery mix valves fight over the same temperature.",
            ge=20,
            le=65,
        ),
    ] = _GROUP_DEFAULTS.converter_warmup_temperature
    idle_mix_position: Annotated[
        ValvePosition,
        Field(
            description="Position of a group's mix valve while none of its converters runs or is in its run-on: 0 sends all of the group's water back into the group, 1 all to the ring."
        ),
    ] = _GROUP_DEFAULTS.idle_mix_position
    converter_run_on: Annotated[
        Seconds,
        Field(
            description="How long a converter keeps its flow after it stops: its switch valve stays open and the group pump keeps running.",
            ge=0,
            le=3600,
        ),
    ] = _GROUP_DEFAULTS.run_on
    heat_dump_tuning: Tuning = (0.01, 0.001, 0.001)
    recovery_mix_tuning: Tuning = (-0.01, -0.001, -0.01)
    brightloops_fwd_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    brightloops_aft_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    ugrids_mix_tuning: Tuning = _GROUP_DEFAULTS.warmup_mix_tuning
    brightloops_fwd_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning
    brightloops_aft_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning
    ugrids_pump_tuning: Tuning = _GROUP_DEFAULTS.pump_tuning

    @model_validator(mode="after")
    def check_recovery_below_maximum_supply(self) -> Self:
        if self.recovery_temperature >= self.maximum_supply_temperature:
            raise ValueError(
                "Recovery temperature must be below the maximum supply temperature"
            )
        return self

    @model_validator(mode="after")
    def check_warmup_below_recovery(self) -> Self:
        # Closer to the recovery temperature, the group mix and the recovery mix
        # both hold the same temperature and work against each other.
        highest_warmup_temperature = self.recovery_temperature - MINIMUM_WARMUP_GAP
        if self.warmup_temperature > highest_warmup_temperature:
            raise ValueError(
                f"Warmup temperature must be at least {MINIMUM_WARMUP_GAP} K "
                "below the recovery temperature"
            )
        return self


class DcControllerState(ControlState[DcControlValues, DcParameters, DcControlMode]):
    dc_heat_dump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_recovery_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_brightloops_aft_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_brightloops_aft_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_brightloops_fwd_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_brightloops_fwd_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_ugrids_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    dc_ugrids_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]


def brightloops_aft_parameters(dc_parameters: DcParameters) -> ConvertersParameters:
    return ConvertersParameters(
        converter_warmup_temperature=dc_parameters.warmup_temperature,
        converter_flow_setpoint=dc_parameters.brightloop_flow_setpoint,
        warmup_mix_tuning=dc_parameters.brightloops_aft_mix_tuning,
        pump_tuning=dc_parameters.brightloops_aft_pump_tuning,
        idle_mix_position=dc_parameters.idle_mix_position,
        run_on=dc_parameters.converter_run_on,
    )


def brightloops_fwd_parameters(dc_parameters: DcParameters) -> ConvertersParameters:
    return ConvertersParameters(
        converter_warmup_temperature=dc_parameters.warmup_temperature,
        converter_flow_setpoint=dc_parameters.brightloop_flow_setpoint,
        warmup_mix_tuning=dc_parameters.brightloops_fwd_mix_tuning,
        pump_tuning=dc_parameters.brightloops_fwd_pump_tuning,
        idle_mix_position=dc_parameters.idle_mix_position,
        run_on=dc_parameters.converter_run_on,
    )


def ugrids_parameters(dc_parameters: DcParameters) -> ConvertersParameters:
    return ConvertersParameters(
        converter_warmup_temperature=dc_parameters.warmup_temperature,
        converter_flow_setpoint=dc_parameters.ugrid_flow_setpoint,
        warmup_mix_tuning=dc_parameters.ugrids_mix_tuning,
        pump_tuning=dc_parameters.ugrids_pump_tuning,
        idle_mix_position=dc_parameters.idle_mix_position,
        run_on=dc_parameters.converter_run_on,
    )


class DcControl(
    Control[
        DcSensorValues, DcControlValues, DcParameters, DcControlMode, DcControllerState
    ]
):
    def __init__(
        self,
        parameters: DcParameters,
        time_fn: Callable[[], datetime],
    ) -> None:
        self._parameters = parameters
        self._time = time_fn
        self._current_values = DcControlValues.initial(self._time())

        self._heat_dump_controller = PidController[Ratio, Celsius](
            initial=self._current_values.dc_mix_exchanger.setpoint.value,
            setpoint=lambda: self._parameters.maximum_supply_temperature,
            tuning=lambda: self._parameters.heat_dump_tuning,
            time_fn=self._time,
        )

        self._heat_dump_controller.enable()  # always enabled

        self._recovery_mix_controller = PidController[Ratio, Celsius](
            initial=self._current_values.dc_mix_recovery.setpoint.value,
            setpoint=lambda: self._parameters.recovery_temperature,
            tuning=lambda: self._parameters.recovery_mix_tuning,
            time_fn=self._time,
        )

        self._recovery_mix_controller.enable()  # always enabled

        self._brightloops_aft_control = ConvertersControl(
            brightloops_aft_parameters(parameters),
            initial_control_values=ConvertersControlValues(
                pump=self._current_values.dc_pump_aft,
                mix=self._current_values.dc_mix_aft,
                switches=[
                    self._current_values.dc_switch_aft1,
                    self._current_values.dc_switch_aft2,
                    self._current_values.dc_switch_aft3,
                    self._current_values.dc_switch_aft4,
                ],
            ),
            time_fn=self._time,
        )

        self._brightloops_fwd_control = ConvertersControl(
            brightloops_fwd_parameters(parameters),
            initial_control_values=ConvertersControlValues(
                pump=self._current_values.dc_pump_fwd,
                mix=self._current_values.dc_mix_fwd,
                switches=[
                    self._current_values.dc_switch_fwd1,
                    self._current_values.dc_switch_fwd2,
                ],
            ),
            time_fn=self._time,
        )

        self._ugrids_control = ConvertersControl(
            ugrids_parameters(parameters),
            initial_control_values=ConvertersControlValues(
                pump=self._current_values.dc_pump_ugrid,
                mix=self._current_values.dc_mix_ugrid,
                switches=[
                    self._current_values.dc_switch_ugrid1,
                    self._current_values.dc_switch_ugrid2,
                ],
            ),
            time_fn=self._time,
        )

    @property
    def parameters(self) -> DcParameters:
        return self._parameters

    def update_parameters(self, parameters: DcParameters) -> None:
        self._parameters = parameters
        self._brightloops_aft_control.update_parameters(
            brightloops_aft_parameters(parameters)
        )
        self._brightloops_fwd_control.update_parameters(
            brightloops_fwd_parameters(parameters)
        )
        self._ugrids_control.update_parameters(ugrids_parameters(parameters))

    @property
    def mode(self) -> DcControlMode:
        return DcControlMode(
            brightloops_aft=self._brightloops_aft_control.mode,
            brightloops_fwd=self._brightloops_fwd_control.mode,
            ugrids=self._ugrids_control.mode,
        )

    def initial(self) -> tuple[DcControlValues, DcControllerState]:
        timestamp = self._time()
        return (
            DcControlValues.initial(timestamp),
            DcControllerState.initial(timestamp),
        )

    def control(
        self, sensor_values: DcSensorValues
    ) -> tuple[DcControlValues, DcControllerState]:
        self._control_heat_dump(sensor_values)
        self._control_recovery_mix(sensor_values)

        brightloops_aft, brightloops_fwd, ugrids = self._control_groups(sensor_values)

        return (
            self._current_values,
            DcControllerState(
                dc_heat_dump_controller=self._heat_dump_controller.values(),
                dc_recovery_mix_controller=self._recovery_mix_controller.values(),
                dc_brightloops_aft_pump_controller=brightloops_aft.converters_pump_controller,
                dc_brightloops_aft_warmup_mix_controller=brightloops_aft.converters_warmup_mix_controller,
                dc_brightloops_fwd_pump_controller=brightloops_fwd.converters_pump_controller,
                dc_brightloops_fwd_warmup_mix_controller=brightloops_fwd.converters_warmup_mix_controller,
                dc_ugrids_pump_controller=ugrids.converters_pump_controller,
                dc_ugrids_warmup_mix_controller=ugrids.converters_warmup_mix_controller,
                parameters=self._parameters,
                control_mode=self.mode,
            ),
        )

    def _control_heat_dump(self, sensor_values: DcSensorValues) -> None:
        if self._heat_dump_controller.enabled():
            self._current_values.dc_mix_exchanger.setpoint = Stamped(
                value=self._heat_dump_controller(
                    sensor_values.dc_temperature_supply.temperature.value
                ),
                timestamp=self._time(),
            )

    def _control_recovery_mix(self, sensor_values: DcSensorValues) -> None:
        if self._recovery_mix_controller.enabled():
            self._current_values.dc_mix_recovery.setpoint = Stamped(
                value=self._recovery_mix_controller(
                    sensor_values.dc_temperature_recovery.temperature.value
                ),
                timestamp=self._time(),
            )

    def _update_group_control_values(
        self,
        brightloops_aft_control_values: ConvertersControlValues,
        brightloops_fwd_control_values: ConvertersControlValues,
        ugrids_control_values: ConvertersControlValues,
    ) -> None:
        self._current_values.dc_pump_aft = brightloops_aft_control_values.pump
        self._current_values.dc_pump_fwd = brightloops_fwd_control_values.pump
        self._current_values.dc_pump_ugrid = ugrids_control_values.pump
        self._current_values.dc_mix_aft = brightloops_aft_control_values.mix
        self._current_values.dc_mix_fwd = brightloops_fwd_control_values.mix
        self._current_values.dc_mix_ugrid = ugrids_control_values.mix
        self._current_values.dc_switch_aft1 = brightloops_aft_control_values.switches[0]
        self._current_values.dc_switch_aft2 = brightloops_aft_control_values.switches[1]
        self._current_values.dc_switch_aft3 = brightloops_aft_control_values.switches[2]
        self._current_values.dc_switch_aft4 = brightloops_aft_control_values.switches[3]
        self._current_values.dc_switch_fwd1 = brightloops_fwd_control_values.switches[0]
        self._current_values.dc_switch_fwd2 = brightloops_fwd_control_values.switches[1]
        self._current_values.dc_switch_ugrid1 = ugrids_control_values.switches[0]
        self._current_values.dc_switch_ugrid2 = ugrids_control_values.switches[1]

    def _control_groups(
        self, sensor_values: DcSensorValues
    ) -> tuple[
        ConvertersControllerState, ConvertersControllerState, ConvertersControllerState
    ]:
        brightloops_aft_control_values, brightloops_aft_controller_state = (
            self._brightloops_aft_control.control(
                sensor_values.dc_brightloops_aft_converters
            )
        )

        brightloops_fwd_control_values, brightloops_fwd_controller_state = (
            self._brightloops_fwd_control.control(
                sensor_values.dc_brightloops_fwd_converters
            )
        )

        ugrids_control_values, ugrids_controller_state = self._ugrids_control.control(
            sensor_values.dc_ugrids_converters
        )

        self._update_group_control_values(
            brightloops_aft_control_values,
            brightloops_fwd_control_values,
            ugrids_control_values,
        )

        return (
            brightloops_aft_controller_state,
            brightloops_fwd_controller_state,
            ugrids_controller_state,
        )


class DcAlarms(BaseAlarms[DcSensorValues, DcControlValues, DcControllerState]):
    pass


DC_MODULE_DESCRIPTION = ModuleDescription(
    DcSensorValues,
    DcControlValues,
    DcParameters,
    DcControl,
    DcControllerState,
    DcAlarms,
)
