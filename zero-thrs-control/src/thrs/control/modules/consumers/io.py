from datetime import UTC, datetime
from typing import Annotated, Self, override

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
)
from thrs.input_output.root_types import (
    AmcsHeartbeatControlValues,
    AmcsModeSensorValues,
)


class ConsumersSensorValues(AmcsModeSensorValues):
    model_config = ConfigDict(
        alias_generator=to_snake,
        use_enum_values=True,
        validate_by_name=True,
    )

    # Mode is mirrored from PCM: consumers has no AMCS mode of its own.
    mode: Annotated[
        AmcsModeStatus,
        component_meta(
            included_in_fmu=False,
            topic_override=TopicOverride(path="500000-thrs/pcm/mode"),
        ),
    ]

    consumers_temperature_dhw_return: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-48", component_type="temperature_sensor"),
    ]
    consumers_temperature_adsorption_return: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-49", component_type="temperature_sensor"),
    ]
    consumers_temperature_dhw_supply: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-53", component_type="temperature_sensor"),
    ]
    consumers_temperature_adsorption_supply: Annotated[
        sensor.TemperatureSensor,
        component_meta(yard_tag="50001038-54", component_type="temperature_sensor"),
    ]
    consumers_flow_dhw: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001058-07", component_type="flow_sensor"),
    ]
    consumers_flow_adsorption: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001058-08", component_type="flow_sensor"),
    ]
    consumers_flow_bypass: Annotated[
        sensor.FlowSensor,
        component_meta(yard_tag="50001192", component_type="flow_sensor"),
    ]
    consumers_flowcontrol_adsorption: Annotated[
        sensor.Valve,
        valve_meta(
            yard_tag="50001061", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_flowcontrol_bypass: Annotated[
        sensor.Valve,
        valve_meta(
            yard_tag="50001062-01", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_flowcontrol_dhw: Annotated[
        sensor.Valve,
        valve_meta(
            yard_tag="50001065-01", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_switch_adsorption: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001066-02", component_type="valve", valve_type="switch"),
    ]

    consumers_switch_dhw: Annotated[
        sensor.Valve,
        valve_meta(yard_tag="50001067-15", component_type="valve", valve_type="switch"),
    ]

    @computed_field(
        json_schema_extra=computed_meta(
            yard_tag="50001003",
            component_type="heat_transfer",
            included_in_fmu=False,
        )
    )
    @property
    def consumers_adsorption_exchanger(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors(
            temperature_supply=self.consumers_temperature_adsorption_supply.temperature,
            temperature_return=self.consumers_temperature_adsorption_return.temperature,
            flow=self.consumers_flow_adsorption.flow,
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "consumers_temperature_adsorption_supply"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "consumers_temperature_adsorption_return"
            ),
            flow_source=sensor.extract_source_yardtag(
                self, "consumers_flow_adsorption"
            ),
        )

    @computed_field(
        json_schema_extra=computed_meta(
            yard_tag="50001007",
            component_type="heat_transfer",
            included_in_fmu=False,
        )
    )
    @property
    def consumers_dhw_exchanger(self) -> sensor.HeatTransferDevice:
        return sensor.HeatTransferDevice.from_sensors(
            temperature_supply=self.consumers_temperature_dhw_supply.temperature,
            temperature_return=self.consumers_temperature_dhw_return.temperature,
            flow=self.consumers_flow_dhw.flow,
            heat_transfer_conversion=GLYCOL_20_HEAT_TRANSFER_CONVERSION,
            temperature_supply_source=sensor.extract_source_yardtag(
                self, "consumers_temperature_dhw_supply"
            ),
            temperature_return_source=sensor.extract_source_yardtag(
                self, "consumers_temperature_dhw_return"
            ),
            flow_source=sensor.extract_source_yardtag(self, "consumers_flow_dhw"),
        )


class ConsumersControlValues(AmcsHeartbeatControlValues):
    model_config = ConfigDict(
        alias_generator=to_snake,
        use_enum_values=True,
        validate_by_name=True,
    )

    consumers_flowcontrol_adsorption: Annotated[
        control.Valve,
        valve_meta(
            yard_tag="50001061", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_flowcontrol_bypass: Annotated[
        control.Valve,
        valve_meta(
            yard_tag="50001062-01", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_flowcontrol_dhw: Annotated[
        control.Valve,
        valve_meta(
            yard_tag="50001065-01", component_type="valve", valve_type="flowcontrol"
        ),
    ]
    consumers_switch_adsorption: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001066-02", component_type="valve", valve_type="switch"),
    ]

    consumers_switch_dhw: Annotated[
        control.Valve,
        valve_meta(yard_tag="50001067-15", component_type="valve", valve_type="switch"),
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
            (values.consumers_flowcontrol_adsorption, control.Valve.OPEN),
            (values.consumers_flowcontrol_bypass, control.Valve.OPEN),
            (values.consumers_flowcontrol_dhw, control.Valve.OPEN),
            (values.consumers_switch_adsorption, control.Valve.OPEN),
            (values.consumers_switch_dhw, control.Valve.OPEN),
        ):
            valve.setpoint = Stamped(value=setpoint, timestamp=stamped_at)
        return values


class ConsumersSimulationInputs(ThrsValues):
    consumers_adsorption_supply: simulation.Boundary
    consumers_dhw_supply: simulation.Boundary
    consumers_pcm_supply: simulation.Boundary
    mode: Annotated[AmcsModeStatus, component_meta(included_in_fmu=False)]


class ConsumersSimulationOutputs(ThrsValues):
    consumers_adsorption_exchanger: simulation.ExchangerBoundary
    consumers_adsorption_return: simulation.TemperatureBoundary
    consumers_dhw_exchanger: simulation.ExchangerBoundary
    consumers_dhw_return: simulation.TemperatureBoundary
    consumers_pcm_return: simulation.Boundary
