from typing import Annotated, Self

from pydantic import Field, model_validator

from thrs.control.modules.pvt.group import PvtGroupControlMode, PvtGroupParameters
from thrs.control.modules.pvt.io import PvtControlValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import ThrsValues, component_meta
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import Celsius, Dutypoint, Tuning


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


class PvtControllerState(ControlState[PvtControlValues, PvtParameters, PvtControlMode]):
    pvt_heat_dump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_main_aft_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_main_aft_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_main_fwd_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_main_fwd_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_owners_warmup_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    pvt_owners_pump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
