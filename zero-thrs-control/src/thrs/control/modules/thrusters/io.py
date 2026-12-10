from datetime import UTC, datetime
from typing import Annotated, Self, cast, override

from pydantic import ConfigDict, computed_field
from pydantic.alias_generators import to_snake

from thrs.input_output.base import (
    Stamped,
    ThrsValues,
    TopicOverride,
    component_meta,
    computed_meta,
    valve_meta,
)
from thrs.input_output.definitions import control, sensor, simulation
from thrs.input_output.definitions.system import AmcsModeStatus
from thrs.input_output.definitions.units import (
    GLYCOL_20_HEAT_TRANSFER_CONVERSION,
    OptionalCelsius,
    PcsMode,
)
from thrs.input_output.root_types import (
    AmcsHeartbeatControlValues,
    AmcsModeSensorValues,
)


class ThrustersSensorValues(AmcsModeSensorValues):
    model_config = ConfigDict(
        alias_generator=to_snake,
        use_enum_values=True,
        validate_by_name=True,
    )

    thrusters_pump1: Annotated[
        sensor.Pump, component_meta(yard_tag="50001194", component_type="pump")
    ]
    thrusters_pump2: Annotated[
        sensor.Pump, component_meta(yard_tag="50001195", component_type="pump")
    ]
    thrusters_temperature_aft: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-01", component_type="temperature_sensor"),
    ]
    thrusters_temperature_fwd: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-02", component_type="temperature_sensor"),
    ]
    thrusters_temperature_supply: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-28", component_type="temperature_sensor"),
    ]
    thrusters_temperature_recovery_mix: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-30", component_type="temperature_sensor"),
    ]
    thrusters_mix_recovery: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001074", component_type="valve", valve_type="mix"),
    ]
    thrusters_mix_exchanger: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001214-01", component_type="valve", valve_type="mix"),
    ]
    thrusters_flow_fwd: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001057-22", component_type="flow_sensor"),
    ]
    thrusters_flow_aft: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001218-02", component_type="flow_sensor"),
    ]
    thrusters_flowcontrol_aft: Annotated[
        sensor.Valve,
        valve_meta(
            yard_tag="50001215", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    thrusters_flowcontrol_fwd: Annotated[
        sensor.Valve,
        valve_meta(
            yard_tag="50001064-02", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    thrusters_switch_recovery: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001066-03", component_type="valve", valve_type="switch"),
    ]
    thrusters_switch_aft: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001091-01", component_type="valve", valve_type="switch"),
    ]
    thrusters_switch_fwd: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001091-02", component_type="valve", valve_type="switch"),
    ]
    thrusters_flow_recovery: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001218-01", component_type="flow_sensor"),
    ]
    thrusters_pressure_discharge: Annotated[
        sensor.PressureSensor,
        component_meta(yard_tag="50001097-01", component_type="pressure_sensor"),
    ]
    thrusters_pressure_system: Annotated[
        sensor.PressureSensor,
        component_meta(yard_tag="50001097-02", component_type="pressure_sensor"),
    ]
    thrusters_thruster_aft: Annotated[
        sensor.Thruster,
        component_meta(
            yard_tag="15001001",
            component_type="thruster",
            included_in_fmu=False,
            topic_override=TopicOverride(path="dummy-pcs/thruster-aft-active"),
        ),
    ] = sensor.Thruster(  # TODO: Remove default
        active=Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))
    )

    @computed_field(
        json_schema_extra=computed_meta(
            yard_tag="15001001",
            component_type="heat_transfer",
            included_in_fmu=False,
        )
    )
    @property
    def thrusters_thruster_aft_heat(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors(
            temperature_supply=self.thrusters_temperature_supply.temperature,
            temperature_return=self.thrusters_temperature_aft.temperature,
            flow=self.thrusters_flow_aft.flow,
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_supply"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_aft"
            ),
            flow_source=sensor.extract_source_yardtag(self, "thrusters_flow_aft"),
        )

    thrusters_thruster_fwd: Annotated[
        sensor.Thruster,
        component_meta(
            yard_tag="15001002",
            component_type="thruster",
            included_in_fmu=False,
            topic_override=TopicOverride(path="dummy-pcs/thruster-fwd-active"),
        ),
    ] = sensor.Thruster(  # TODO: Remove default
        active=Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))
    )

    @computed_field(
        json_schema_extra=computed_meta(
            yard_tag="15001002",
            component_type="heat_transfer",
            included_in_fmu=False,
        )
    )
    @property
    def thrusters_thruster_fwd_heat(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors(
            temperature_supply=self.thrusters_temperature_supply.temperature,
            temperature_return=self.thrusters_temperature_fwd.temperature,
            flow=self.thrusters_flow_fwd.flow,
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_supply"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_fwd"
            ),
            flow_source=sensor.extract_source_yardtag(self, "thrusters_flow_fwd"),
        )

    thrusters_pcs: Annotated[
        sensor.Pcs,
        component_meta(
            yard_tag="1500",
            component_type="pcs",
            included_in_fmu=False,
            topic_override=TopicOverride(path="dummy-pcs/pcs-mode"),
        ),
    ] = sensor.Pcs(  # TODO: Remove default
        mode=Stamped(value=PcsMode.OFF, timestamp=datetime.fromtimestamp(0, UTC))
    )

    @computed_field(
        json_schema_extra=computed_meta(
            component_type="calculated_temperature", included_in_fmu=False
        )
    )
    @property
    def thrusters_temperature_recovery(self) -> sensor.CalculatedTemperature:
        """The average temperature after thrusters before optional mix with pcm."""
        return sensor.CalculatedTemperature.from_weighted_sensors(
            [self.thrusters_flow_aft.flow, self.thrusters_flow_fwd.flow],
            [self.thrusters_temperature_aft, self.thrusters_temperature_fwd],
            None,  # No flow, no temperature
        )

    @computed_field(
        json_schema_extra=computed_meta(
            component_type="calculated_temperature", included_in_fmu=False
        )
    )
    @property
    def thrusters_temperature_pre_cooler(self) -> sensor.CalculatedTemperature:
        """The temperature after the thrusters and mix with pcm.

        If this was an actual sensor it would have been located just before the inlet to the seawater exchanger.
        """
        if sensor.valves_open_closed(
            open_valves=[self.thrusters_switch_fwd, self.thrusters_switch_aft]
        ):
            # If switches to A we can return a real sensor
            return self.thrusters_temperature_recovery

        if sensor.valves_open_closed(
            closed_valves=[self.thrusters_switch_fwd, self.thrusters_switch_aft]
        ):
            # If switches to B we need to calculate
            return sensor.CalculatedTemperature(
                temperature=cast(
                    Stamped[OptionalCelsius],
                    self.thrusters_temperature_recovery_mix.temperature,
                )
            )

        # If valves are not both completely closed or opened, we don't know the temp
        return sensor.CalculatedTemperature(
            temperature=Stamped.combine(
                self.thrusters_switch_fwd.position_rel,
                self.thrusters_switch_aft.position_rel,
                value=None,
            )
        )

    @computed_field(
        json_schema_extra=computed_meta(
            component_type="calculated_flow", included_in_fmu=False
        )
    )
    @property
    def thrusters_flow(self) -> sensor.CalculatedFlow:
        return sensor.CalculatedFlow.from_summed_sensors(
            self.thrusters_flow_aft, self.thrusters_flow_fwd
        )

    @computed_field(
        json_schema_extra=computed_meta(
            yard_tag="50001001", component_type="heat_transfer", included_in_fmu=False
        )
    )
    @property
    def thrusters_seawater_exchanger(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors_with_mix_valve(
            temperature_supply=self.thrusters_temperature_pre_cooler.temperature,
            temperature_return=self.thrusters_temperature_supply.temperature,
            flow=self.thrusters_flow.flow,
            mix_valve=self.thrusters_mix_exchanger,
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_pre_cooler"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_supply"
            ),
        )

    pcm_temperature_producers_supply: Annotated[
        sensor.TemperatureSensor,
        component_meta(
            yard_tag="50001038-55",
            component_type="temperature_sensor",
            topic_override=TopicOverride(
                path="500000-thrs/pcm/pcm-temperature-producers-supply"
            ),
            included_in_fmu=False,
        ),
    ]

    @computed_field(
        json_schema_extra=computed_meta(
            component_type="heat_transfer", included_in_fmu=False
        )
    )
    @property
    def thrusters_pcm_heat(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors(
            temperature_supply=self.thrusters_temperature_recovery.temperature,
            temperature_return=self.pcm_temperature_producers_supply.temperature,
            flow=self.thrusters_flow_recovery.flow,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "thrusters_temperature_recovery"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "pcm_temperature_producers_supply"
            ),
            flow_source=sensor.extract_source_yardtag(self, "thrusters_flow_recovery"),
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
        )


class ThrustersControlValues(AmcsHeartbeatControlValues):
    model_config = ConfigDict(
        alias_generator=to_snake,
        use_enum_values=True,
        validate_by_name=True,
    )

    thrusters_pump1: Annotated[
        control.Pump, component_meta(yard_tag="50001194", component_type="pump")
    ]
    thrusters_pump2: Annotated[
        control.Pump, component_meta(yard_tag="50001195", component_type="pump")
    ]
    thrusters_mix_recovery: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001074", component_type="valve", valve_type="mix"),
    ]
    thrusters_mix_exchanger: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001214-01", component_type="valve", valve_type="mix"),
    ]
    thrusters_flowcontrol_aft: Annotated[
        control.Valve,
        valve_meta(
            yard_tag="50001215", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    thrusters_flowcontrol_fwd: Annotated[
        control.Valve,
        valve_meta(
            yard_tag="50001064-02", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    thrusters_switch_recovery: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001066-03", component_type="valve", valve_type="switch"),
    ]
    thrusters_switch_aft: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001091-01", component_type="valve", valve_type="switch"),
    ]
    thrusters_switch_fwd: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001091-02", component_type="valve", valve_type="switch"),
    ]

    @override
    @classmethod
    def initial(cls, timestamp: datetime | None = None) -> Self:
        """The starting control values.

        Every component is at its initial value, except the valves that start
        away from 0.
        """
        stamped_at = timestamp or datetime.now(UTC)
        values = super().initial(stamped_at)
        for valve, setpoint in (
            (values.thrusters_mix_exchanger, control.Valve.MIXING_A_TO_AB),
            (values.thrusters_switch_recovery, control.Valve.OPEN),
        ):
            valve.setpoint = Stamped(value=setpoint, timestamp=stamped_at)
        return values


class ThrustersSimulationInputs(ThrsValues):
    thrusters_thruster_aft: simulation.Thruster
    thrusters_thruster_fwd: simulation.Thruster
    thrusters_seawater_supply: simulation.Boundary
    thrusters_pcm_supply: simulation.TemperatureBoundary
    thrusters_pcs: simulation.Pcs
    mode: Annotated[AmcsModeStatus, component_meta(included_in_fmu=False)]

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def pcm_temperature_producers_supply(self) -> sensor.TemperatureSensor:
        return sensor.TemperatureSensor(
            temperature=self.thrusters_pcm_supply.temperature
        )


class ThrustersSimulationOutputs(ThrsValues):
    thrusters_seawater_return: simulation.TemperatureBoundary
    thrusters_pcm_supply: simulation.FlowBoundary
    thrusters_pcm_return: simulation.Boundary
