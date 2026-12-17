from typing import Annotated, Self

from pydantic import Field, model_validator

from thrs.control.modules.dc.converters import (
    ConvertersControlMode,
    ConvertersParameters,
)
from thrs.control.modules.dc.io import DcControlValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import ThrsValues, component_meta
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    Celsius,
    LMin,
    Seconds,
    Tuning,
    ValvePosition,
)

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
