from typing import Annotated, Self

from pydantic import model_validator

from thrs.control.modules.drives.io import DrivesControlValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import ThrsValues, component_meta
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import Celsius, DeltaT, LMin, Tuning


class ShorepowerControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"


class PropulsionControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_standby(self) -> bool:
        return self.mode == "standby"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"

    @property
    def is_cooldown(self) -> bool:
        return self.mode == "cooldown"


class DrivesControlMode(ControlMode):
    shorepower: ShorepowerControlMode
    propulsion: PropulsionControlMode


class DrivesParameters(ThrsValues):
    shorepower_maximum_supply_temperature: Celsius = 35
    propulsion_maximum_supply_temperature: Celsius = 60
    shorepower_recovery_temperature: Celsius = 30
    propulsion_recovery_temperature: Celsius = 50
    shorepower_flow_setpoint: LMin = 20
    shorepower_minimum_flow: LMin = 1
    propulsion_drives_flow_setpoint: LMin = 30
    cooldown_temperature_difference: DeltaT = 1
    pump_tuning: Tuning = (0.01, 0.001, 0)
    recovery_mix_tuning: Tuning = (-0.1, -0.0005, 0)
    heat_dump_tuning: Tuning = (0.05, 0.01, 0)
    aft_flow_balance_tuning: Tuning = (0.01, 0.001, 0)
    fwd_flow_balance_tuning: Tuning = (0.01, 0.001, 0)

    @model_validator(mode="after")
    def _recovery_below_maximum_supply(self) -> Self:
        if (
            self.shorepower_recovery_temperature
            >= self.shorepower_maximum_supply_temperature
        ):
            raise ValueError(
                "The shore power recovery temperature must be below the shore power "
                "maximum supply temperature"
            )
        if (
            self.propulsion_recovery_temperature
            >= self.propulsion_maximum_supply_temperature
        ):
            raise ValueError(
                "The propulsion recovery temperature must be below the propulsion "
                "maximum supply temperature"
            )
        return self


class DrivesControllerState(
    ControlState[DrivesControlValues, DrivesParameters, DrivesControlMode]
):
    drives_heat_dump_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_recovery_mix_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_pump_controller_shorepower: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_pump_controller_propulsion: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_aft_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
    drives_fwd_flow_controller: Annotated[
        PidControllerValues, component_meta(component_type="pid_controller")
    ]
