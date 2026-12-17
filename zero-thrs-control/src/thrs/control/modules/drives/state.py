from typing import Annotated, Self

from pydantic import Field, model_validator

from thrs.control.modules.drives.io import DrivesControlValues
from thrs.control.state import ControlMode, ControlState
from thrs.input_output.base import ThrsValues, component_meta
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import (
    Celsius,
    DeltaT,
    Dutypoint,
    LMin,
    Tuning,
    ValvePosition,
)


class ShorepowerControlMode(ControlMode):
    mode: str

    @property
    def is_idle(self) -> bool:
        return self.mode == "idle"

    @property
    def is_recovery(self) -> bool:
        return self.mode == "recovery"


class PropulsionDrivesControlMode(ControlMode):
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
    drives: PropulsionDrivesControlMode


class DrivesParameters(ThrsValues):
    shorepower_maximum_supply_temperature: Annotated[
        Celsius,
        Field(
            description="Highest supply temperature while shore power is on, also while a pod runs. Above it, the water is cooled with seawater. The shore power converters have run on a supply up to about 50 °C on board; the P&ID gives 35 °C.",
            ge=0,
            le=65,
        ),
    ] = 55
    propulsion_maximum_supply_temperature: Annotated[
        Celsius,
        Field(
            description="Highest supply temperature with only the pods on. Above it, the water is cooled with seawater. The drives need their supply below 65 °C.",
            ge=0,
            le=65,
        ),
    ] = 60
    shorepower_recovery_temperature: Annotated[
        Celsius,
        Field(
            description="While shore power is on, the PID setpoint for the water going to the DHW exchanger. Must be below the shore power maximum supply temperature.",
            ge=0,
            le=65,
        ),
    ] = 40
    propulsion_recovery_temperature: Annotated[
        Celsius,
        Field(
            description="With only the pods on, the PID setpoint for the water going to the DHW exchanger. Must be below the propulsion maximum supply temperature.",
            ge=0,
            le=65,
        ),
    ] = 50
    shorepower_flow_setpoint: Annotated[
        LMin,
        Field(
            description="Total flow the pump aims for through the shore power converters when only shore power is active.",
            ge=0,
            le=100,
        ),
    ] = 20
    shorepower_minimum_flow: Annotated[
        LMin,
        Field(
            description="Flow below which the pump will run at minimum speed, since the converters will have closed their valves. Set it below the flow the converters draw at low load.",
            ge=0,
            le=100,
        ),
    ] = 1
    shorepower_minimum_pump_dutypoint: Annotated[
        Dutypoint,
        Field(
            description="Lowest pump duty point while shore power is on, also while a pod gets flow. Below it the pump does not push water through the shore power converters: on board 0.4 gave about 1 l/min with the drive valves closed.",
        ),
    ] = 0.4
    propulsion_drives_flow_setpoint: Annotated[
        LMin,
        Field(description="Flow through the two drives of each pod.", ge=0, le=100),
    ] = 30
    flowcontrol_minimum_opening: Annotated[
        ValvePosition,
        Field(
            description="Lowest opening of each pod's flow-control valve. The valve sits at it while the pod's drives need no flow, and the flow balancing never closes it further. On board, flow started just above 0.2; with about 90 s full travel, a valve at this opening gives flow within seconds.",
        ),
    ] = 0.2
    cooldown_temperature_difference: Annotated[
        DeltaT,
        Field(
            description="Difference between a drive's return and its supply below which cooldown stops.",
            gt=0,
            le=20,
        ),
    ] = 1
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
