from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Annotated, Any, Self, cast

from pydantic import (
    AfterValidator,
    Field,
    ModelWrapValidatorHandler,
    field_validator,
    model_serializer,
    model_validator,
)

from thrs.input_output.base import Stamped, StampedWithSource, ThrsValues, field_meta
from thrs.input_output.definitions import control
from thrs.input_output.definitions.units import (
    Bar,
    Celsius,
    DeltaT,
    Empty,
    Hz,
    Joule,
    Liter,
    LMin,
    NoError,
    OnOff,
    Operating,
    OptionalCelsius,
    PcsMode,
    Ratio,
    Seconds,
    Watt,
    WattMeter2,
)
from thrs.input_output.links import Link, link_path


class AmcsComponentAlarms(ThrsValues):
    any_failure_active: Annotated[
        Stamped[bool],
        Field(alias="TF_AnyFailureActive"),
        field_meta(included_in_fmu=False),
    ] = Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))
    any_warning_active: Annotated[
        Stamped[bool],
        Field(alias="TF_AnyWarningActive"),
        field_meta(included_in_fmu=False),
    ] = Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))
    feedback_failure: Annotated[
        Stamped[bool],
        Field(alias="TF_FeedbackFailure"),
        field_meta(included_in_fmu=False),
    ] = Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))
    external_out_of_range: Annotated[
        Stamped[bool],
        Field(alias="TF_ExternalOutOfRange"),
        field_meta(included_in_fmu=False),
    ] = Stamped(value=False, timestamp=datetime.fromtimestamp(0, UTC))


class FlowSensor(ThrsValues):
    flow: Stamped[LMin]
    temperature: Stamped[Celsius]
    quantity: Annotated[Stamped[Liter], field_meta(included_in_fmu=False)] = (
        Stamped(  # TODO: Remove default
            value=0.0, timestamp=datetime.fromtimestamp(0, UTC)
        )
    )


class FlowOnlySensor(ThrsValues):
    flow: Stamped[LMin]


class Pump(AmcsComponentAlarms, ThrsValues):
    speed: Stamped[Hz]
    op_time: Stamped[Seconds] = Stamped(  # TODO: Remove default
        value=0.0, timestamp=datetime.fromtimestamp(0, UTC)
    )
    flow: Stamped[LMin]
    pressure: Annotated[Stamped[Bar], field_meta(included_in_fmu=False)] = (
        Stamped(  # TODO: Remove default
            value=0.0, timestamp=datetime.fromtimestamp(0, UTC)
        )
    )
    energy_consumption: Annotated[Stamped[Joule], field_meta(included_in_fmu=False)] = (
        Stamped(  # TODO: Remove default
            value=0.0, timestamp=datetime.fromtimestamp(0, UTC)
        )
    )

    power_input: Annotated[Stamped[Watt], field_meta(included_in_fmu=False)] = (
        Stamped(  # TODO: Remove default
            value=0.0, timestamp=datetime.fromtimestamp(0, UTC)
        )
    )


class TemperatureSensor(ThrsValues):
    temperature: Stamped[Celsius]


class LevelSensor(ThrsValues):
    level: Stamped[Liter]


class CalculatedTemperature(ThrsValues):
    temperature: Stamped[OptionalCelsius]

    @classmethod
    def from_max_temperature(
        cls, sensors: list[TemperatureSensor]
    ) -> CalculatedTemperature:
        max_sensor = max(sensors, key=lambda sensor: sensor.temperature.value)

        return CalculatedTemperature(
            temperature=Stamped(
                value=max_sensor.temperature.value,
                timestamp=max_sensor.temperature.timestamp,
            )
        )

    @classmethod
    def from_weighted_sensors(
        cls,
        weights: Sequence[Stamped[Ratio | LMin]],
        sensors: Sequence[TemperatureSensor],
        default_if_zero_weight: Celsius | None = None,
    ) -> CalculatedTemperature:
        stamps = [sensor.temperature for sensor in sensors]

        return CalculatedTemperature(
            temperature=weighted_combined_measurement(
                weights,
                stamps,
                default_if_zero_weight,
            ),
        )


class CalculatedFlow(ThrsValues):
    flow: Stamped[LMin]

    @classmethod
    def from_sensors(cls, sensors: list[FlowSensor]) -> CalculatedFlow:
        flows = [sensor.flow for sensor in sensors]
        total_flow = sum(flow.value for flow in flows)

        return CalculatedFlow(
            flow=Stamped.combine(
                *flows,
                value=total_flow,
            )
        )

    @classmethod
    def from_weighted_sensors(
        cls,
        weights: Sequence[Stamped[Ratio | LMin]],
        sensors: Sequence[FlowSensor | Self],
        default_if_zero_weight: LMin,
    ) -> CalculatedFlow:
        stamps = [sensor.flow for sensor in sensors]

        return CalculatedFlow(
            flow=weighted_combined_measurement(
                weights,
                stamps,
                default_if_zero_weight,
            ),
        )

    @classmethod
    def from_summed_sensors(
        cls,
        *sensors: FlowSensor | Self,
    ) -> CalculatedFlow:
        stamps = [sensor.flow for sensor in sensors]

        return CalculatedFlow(
            flow=Stamped.combine(*stamps, value=sum(sensor.value for sensor in stamps))
        )


class TemperatureDelta(ThrsValues):
    delta_t: Stamped[DeltaT]

    @classmethod
    def from_temperature_sensors(
        cls, temperature_supply: Stamped[Celsius], temperature_return: Stamped[Celsius]
    ) -> Self:
        delta_t = Stamped.combine(
            temperature_supply,
            temperature_return,
            value=temperature_return.value - temperature_supply.value,
        )
        return cls(delta_t=delta_t)


class HeatTransferDevice(ThrsValues):
    temperature_supply: StampedWithSource[Celsius | None]
    temperature_return: StampedWithSource[Celsius | None]
    delta_t: Stamped[DeltaT | None]
    flow: StampedWithSource[LMin | None]
    heat: Stamped[Watt | None]

    @classmethod
    def from_links[Values: ThrsValues](
        cls,
        owner: Values,
        *,
        temperature_supply: Reading[Values, Celsius],
        temperature_return: Reading[Values, Celsius],
        flow: Reading[Values, LMin],
        heat_transfer_conversion: float,
    ) -> Self:
        """The heat transfer between a supply and a return temperature at a flow.

        Each reading is a Link to the field of `owner` it reads, which names
        that field once: the field's yard tag is the reading's source. A reading
        that is no field, such as one unknown while a valve is closed, is given
        as it is: its source is "unknown" while it has no value and "calculated"
        once it has one, unless it carries a source of its own.
        """
        temperature_supply = _reading(owner, temperature_supply)
        temperature_return = _reading(owner, temperature_return)
        flow = _reading(owner, flow)
        delta_t: Stamped[Celsius | None] = Stamped.combine(
            temperature_supply,
            temperature_return,
            value=None
            if temperature_supply.value is None or temperature_return.value is None
            else temperature_return.value - temperature_supply.value,
        )
        heat_value = (
            0.0
            if flow.value == 0.0 or delta_t.value == 0.0
            else (
                None
                if flow.value is None or delta_t.value is None
                else flow.value * delta_t.value * heat_transfer_conversion
            )
        )
        heat = Stamped.combine(delta_t, flow, value=heat_value)
        return cls(
            temperature_supply=temperature_supply,
            temperature_return=temperature_return,
            delta_t=delta_t,
            flow=flow,
            heat=heat,
        )

    @classmethod
    def from_links_with_mix_valve[Values: ThrsValues](
        cls,
        owner: Values,
        *,
        temperature_supply: Reading[Values, Celsius],
        temperature_return: Reading[Values, Celsius],
        flow: Reading[Values, LMin],
        mix_valve: Valve,
        heat_transfer_conversion: float,
    ) -> Self:
        """Calculate heat transfer device for seawater exchangers where a mix valve determines the ratio that actually passed the heat exchanger.

        Because the mix valve that is in between the sensors we don't know most values.
        The readings are given as for `from_links`, but the flow, read through
        a Link or given without a source, has the source "unknown".
        """
        supply = _reading(owner, temperature_supply)
        return_ = _reading(owner, temperature_return)
        measured_flow = _reading(owner, flow, source="unknown")
        heat_transfer = cls.from_links(
            owner,
            temperature_supply=supply,
            temperature_return=return_,
            flow=measured_flow,
            heat_transfer_conversion=heat_transfer_conversion,
        )
        if valves_open_closed(closed_valves=[mix_valve]):
            # A closed mix valve closes the bypass, so all measured flow passes the exchanger
            return heat_transfer

        if valves_open_closed(open_valves=[mix_valve]):
            heat_transfer.delta_t = Stamped.combine(mix_valve.position_rel, value=0)
            heat_transfer.flow = StampedWithSource.combine(
                mix_valve.position_rel, value=0, source="calculated"
            )
            heat_transfer.heat = StampedWithSource.combine(
                mix_valve.position_rel, value=0, source="calculated"
            )
        else:
            heat_transfer.delta_t = Stamped.combine(supply, return_, value=None)
            heat_transfer.flow = StampedWithSource.combine(
                measured_flow, value=None, source="unknown"
            )
        heat_transfer.temperature_return = StampedWithSource.combine(
            return_, value=None, source="unknown"
        )

        return heat_transfer


class Valve(AmcsComponentAlarms, ThrsValues):
    position_rel: Stamped[Ratio]

    # TODO: Remove once marpower fixes this on their side
    @field_validator("position_rel")
    @classmethod
    def correct_marpower_range(cls, value: Stamped[Ratio]) -> Stamped[Ratio]:
        if value.value > 1.0:
            value.value /= 100

        return value


def valves_open_closed(
    open_valves: list[Valve] | None = None,
    closed_valves: list[Valve] | None = None,
    tolerance: Ratio = 0.05,
) -> bool:
    if open_valves is None:
        open_valves = []

    if closed_valves is None:
        closed_valves = []

    return all(
        valve.position_rel.value > (control.Valve.OPEN - tolerance)
        for valve in open_valves
    ) and all(
        valve.position_rel.value < (control.Valve.CLOSED + tolerance)
        for valve in closed_valves
    )


def stamped_by_valves[V](valves: Sequence[Valve], value: V) -> Stamped[V]:
    return Stamped.combine(*(valve.position_rel for valve in valves), value=value)


def weighted_combined_measurement[
    Measurement: Celsius | LMin,
    Default: Celsius | LMin | None,
](
    weights: Sequence[Stamped[LMin | Ratio]],
    measurements: Sequence[Stamped[Measurement]],
    default_if_zero_weight: Default,
    negative_weights_allowed: bool = False,
) -> Stamped[Default]:
    """Calculates a weighted average of measurements, typically based on valve positions or flows.

    Args:
        weights: Sequence of Stamped objects containing containing a Flow or Ratio.
        measurements: Sequence of Stamped measurement values corresponding to each
          valve or flow.
        default_if_zero_weight: value to return if total valve position weight
          is 0 (or empty).
        negative_weights_allowed: whether negative weights count; if not, a
          negative weight returns `default_if_zero_weight`.

    Returns:
        The weighted combined measurement as a Stamped[float].

    Raises:
        ValueError: If the length of `weights` does not match `measurements`.
    """
    if not negative_weights_allowed and any(weight.value < 0 for weight in weights):
        return Stamped.combine(*weights, *measurements, value=default_if_zero_weight)

    total_weight = sum(weight.value for weight in weights)

    if total_weight == 0:
        value = default_if_zero_weight
    else:
        weighted_sum = sum(
            weight.value * measurement.value
            for weight, measurement in zip(weights, measurements, strict=True)
        )
        value = cast(Default, weighted_sum / total_weight)

    return Stamped.combine(*weights, *measurements, value=value)


def inverse_ratio(ratio: Stamped[Ratio]) -> Stamped[Ratio]:
    return Stamped(
        value=1 - ratio.value,
        timestamp=ratio.timestamp,
    )


class PressureSensor(ThrsValues):
    pressure: Stamped[Bar]


class Thruster(ThrsValues):
    active: Stamped[OnOff]


# The power stage reports 198 °C when it has no reading, running or not.
NO_READING_POWER_STAGE_TEMPERATURE: Celsius = 150


def _valid_reading(
    temp_power_stage: Stamped[Celsius | None],
) -> Stamped[Celsius | None]:
    if (
        temp_power_stage.value is None
        or temp_power_stage.value < NO_READING_POWER_STAGE_TEMPERATURE
    ):
        return temp_power_stage
    return Stamped(value=None, timestamp=temp_power_stage.timestamp)


# Not a `type` alias: pydantic unwraps a plain `Annotated` so that `field.annotation` is the
# `Stamped` class, which `initial_component` needs to build the field's initial value.
PowerStageTemperature = Annotated[
    Stamped[Celsius | None], AfterValidator(_valid_reading)
]


class PropulsionDrive(ThrsValues):
    active: Annotated[Stamped[OnOff], Field(alias="VpEnable")]
    temp_power_stage: PowerStageTemperature
    power: Stamped[Watt]


class ShorePowerConverter(ThrsValues):
    active: Annotated[Stamped[OnOff], Field(alias="Online")]
    esi_transformer_temperature: Stamped[Celsius]
    esi_igbt_min_temperature: Stamped[Celsius]
    esi_igbt_max_temperature: Stamped[Celsius]
    power: Annotated[Stamped[Watt], Field(alias="EsiAcBusActivePower3Phase")]


class ShorePowerGroup(ThrsValues):
    any_active: Stamped[OnOff]
    max_esi_transformer_temperature: Stamped[Celsius]
    min_esi_igbt_min_temperature: Stamped[Celsius]
    max_esi_igbt_max_temperature: Stamped[Celsius]
    total_power: Stamped[Watt]

    @classmethod
    def from_converters(cls, converters: Sequence[ShorePowerConverter]) -> Self:
        return cls(
            any_active=Stamped.combine(
                *(converter.active for converter in converters),
                value=any(converter.active.value for converter in converters),
            ),
            max_esi_transformer_temperature=Stamped.combine(
                *(converter.esi_transformer_temperature for converter in converters),
                value=max(
                    converter.esi_transformer_temperature.value
                    for converter in converters
                ),
            ),
            min_esi_igbt_min_temperature=Stamped.combine(
                *(converter.esi_igbt_min_temperature for converter in converters),
                value=min(
                    converter.esi_igbt_min_temperature.value for converter in converters
                ),
            ),
            max_esi_igbt_max_temperature=Stamped.combine(
                *(converter.esi_igbt_max_temperature for converter in converters),
                value=max(
                    converter.esi_igbt_max_temperature.value for converter in converters
                ),
            ),
            total_power=Stamped.combine(
                *(converter.power for converter in converters),
                value=sum(converter.power.value for converter in converters),
            ),
        )


class BrightloopConverter(ThrsValues):
    active: Annotated[Stamped[OnOff], Field(alias="Running")]
    cell01_temperature1: Stamped[Celsius]
    cell01_temperature2: Stamped[Celsius]
    cell02_temperature1: Stamped[Celsius]
    cell02_temperature2: Stamped[Celsius]
    power: Annotated[Stamped[Watt], Field(alias="PvPower")]

    @property
    def channel_temperatures(self) -> tuple[Stamped[Celsius], ...]:
        return (
            self.cell01_temperature1,
            self.cell01_temperature2,
            self.cell02_temperature1,
            self.cell02_temperature2,
        )


class Brightloop(ThrsValues):
    active: Stamped[OnOff]
    max_channel_temperature: Stamped[Celsius]
    power: Stamped[Watt]

    @classmethod
    def from_converters(cls, converters: Sequence[BrightloopConverter]) -> Self:
        channel_temperatures = [
            temperature
            for converter in converters
            for temperature in converter.channel_temperatures
        ]
        return cls(
            active=Stamped.combine(
                *(converter.active for converter in converters),
                value=any(converter.active.value for converter in converters),
            ),
            max_channel_temperature=Stamped.combine(
                *channel_temperatures,
                value=max(temperature.value for temperature in channel_temperatures),
            ),
            power=Stamped.combine(
                *(converter.power for converter in converters),
                value=sum(converter.power.value for converter in converters),
            ),
        )


class BrightloopGroup(ThrsValues):
    any_active: Stamped[OnOff]
    max_channel_temperature: Stamped[Celsius]
    total_power: Stamped[Watt]

    @classmethod
    def from_brightloops(cls, brightloops: Sequence[Brightloop]) -> Self:
        return cls(
            any_active=Stamped.combine(
                *(brightloop.active for brightloop in brightloops),
                value=any(brightloop.active.value for brightloop in brightloops),
            ),
            max_channel_temperature=Stamped.combine(
                *(brightloop.max_channel_temperature for brightloop in brightloops),
                value=max(
                    brightloop.max_channel_temperature.value
                    for brightloop in brightloops
                ),
            ),
            total_power=Stamped.combine(
                *(brightloop.power for brightloop in brightloops),
                value=sum(brightloop.power.value for brightloop in brightloops),
            ),
        )


class Ugrid(ThrsValues):
    active: Annotated[Stamped[OnOff], Field(alias="Running")]
    temp_power_stage: PowerStageTemperature
    power: Annotated[Stamped[Watt], Field(alias="PvPower")]


class UgridGroup(ThrsValues):
    any_active: Stamped[OnOff]
    max_temp_power_stage: Stamped[Celsius | None]
    total_power: Stamped[Watt]

    @classmethod
    def from_ugrids(cls, ugrids: Sequence[Ugrid]) -> Self:
        return cls(
            any_active=Stamped.combine(
                *(ugrid.active for ugrid in ugrids),
                value=any(ugrid.active.value for ugrid in ugrids),
            ),
            max_temp_power_stage=Stamped.combine(
                *(ugrid.temp_power_stage for ugrid in ugrids),
                value=max(
                    (
                        ugrid.temp_power_stage.value
                        for ugrid in ugrids
                        if ugrid.temp_power_stage.value is not None
                    ),
                    default=None,
                ),
            ),
            total_power=Stamped.combine(
                *(ugrid.power for ugrid in ugrids),
                value=sum(ugrid.power.value for ugrid in ugrids),
            ),
        )


class Heatpump(ThrsValues):
    on: Stamped[OnOff]
    compressor_speed: Stamped[Ratio]

    @model_validator(mode="wrap")
    @classmethod
    def _read_termodinamica(
        cls, values: Any, handler: ModelWrapValidatorHandler[Self]
    ) -> Self:
        """Read from zero-termodinamica's bridge, in its shape.

        Its values are plain, stamped once for the whole message. A missing or null
        value fails validation.
        """
        if not isinstance(values, dict) or "TimeStamp" not in values:
            return handler(values)

        timestamp = values["TimeStamp"]
        # The bridge reads the compressor speed in percent
        compressor_percent = values.get("compressor_speed")
        return handler(
            {
                "on": {"Value": values.get("power"), "TimeStamp": timestamp},
                "compressor_speed": {
                    "Value": None
                    if compressor_percent is None
                    else compressor_percent / 100,
                    "TimeStamp": timestamp,
                },
            }
        )

    # pydantic takes a serializer's return annotation as the schema of its output: without
    # one, the spec keeps the model's own schema.
    @model_serializer(mode="plain")
    def _write_termodinamica(self):  # pyrefly: ignore[unannotated-return]
        return {
            "power": int(self.on.value),
            "compressor_speed": self.compressor_speed.value * 100,
            "TimeStamp": self.on.timestamp,
        }


class Pvt(ThrsValues):
    power: Stamped[Watt]


class Pcs(ThrsValues):
    mode: Annotated[Stamped[PcsMode], Field(alias="PropellorSailingMode")]


class LevelSwitch(ThrsValues):
    empty: Stamped[Empty]


# Leaving in commented fields as we might need these IOs in the future, but need to accomodate for them in the SimulationInputs or in the FMU first as they are currently not part of the FMU. For now, they are to be used as reference for the IOs that we might want to add in the future.
class AdsorptionChiller(ThrsValues):
    operating: Stamped[Operating]
    no_error: Stamped[NoError]
    free_cooling: Stamped[OnOff]
    # cooler_ventilator_speed: Annotated[
    #    Stamped[Ratio], field_meta(included_in_fmu=False)
    # ]
    # fault_cooler: Annotated[Stamped[Error], field_meta(included_in_fmu=False)]
    temperature_hot_in: Stamped[Celsius]
    temperature_hot_out: Stamped[Celsius]
    temperature_waste_in: Stamped[Celsius]
    temperature_waste_out: Stamped[Celsius]
    temperature_cold_in: Stamped[Celsius]
    temperature_cold_out: Stamped[Celsius]
    # temperature_seawater: Annotated[Stamped[Celsius], field_meta(included_in_fmu=False)]
    # available_temperature_hot: Annotated[
    #    Stamped[Celsius], field_meta(included_in_fmu=False)
    # ]
    # available_temperature_cold: Annotated[
    #    Stamped[Celsius], field_meta(included_in_fmu=False)
    # ]
    # available_temperature_waste: Annotated[Stamped[Celsius], field_meta(included_in_fmu=False)]
    # operating_hours_adsorption: Annotated[
    #    Stamped[Seconds], field_meta(included_in_fmu=False)
    # ]
    # operating_hours_free_cooling: Annotated[
    #    Stamped[Seconds], field_meta(included_in_fmu=False)
    # ]
    # cooling_energy: Annotated[Stamped[Joule], field_meta(included_in_fmu=False)]
    pump_speed_hot: Stamped[Ratio]
    pump_speed_cold: Stamped[Ratio]
    pump_speed_waste: Stamped[Ratio]
    # no_cold_flow: Annotated[Stamped[Error], field_meta(included_in_fmu=False)]
    # freeze_protection: Annotated[Stamped[Error], field_meta(included_in_fmu=False)]
    # low_cooling_capacity: Annotated[Stamped[Error], field_meta(included_in_fmu=False)]
    # collective_fault_temperature_sensors: Annotated[
    #    Stamped[Error], field_meta(included_in_fmu=False)
    # ]
    # collective_fault_pumps: Annotated[Stamped[Error], field_meta(included_in_fmu=False)]
    # power_last_half_cycle: Annotated[Stamped[Watt], field_meta(included_in_fmu=False)]


class PowerSensor(ThrsValues):
    flow: Stamped[LMin]
    power: Stamped[Watt]
    delta_t: Stamped[DeltaT]
    temperature_warm: Stamped[Celsius]
    temperature_cold: Stamped[Celsius]


class Pyranometer(ThrsValues):
    irradiance: Stamped[WattMeter2]


__all__ = [
    "AdsorptionChiller",
    "Brightloop",
    "BrightloopConverter",
    "BrightloopGroup",
    "CalculatedFlow",
    "CalculatedTemperature",
    "FlowOnlySensor",
    "FlowSensor",
    "HeatTransferDevice",
    "Heatpump",
    "LevelSensor",
    "LevelSwitch",
    "Pcs",
    "PowerSensor",
    "PressureSensor",
    "PropulsionDrive",
    "Pump",
    "Pvt",
    "Pyranometer",
    "ShorePowerConverter",
    "ShorePowerGroup",
    "TemperatureDelta",
    "TemperatureSensor",
    "Thruster",
    "Ugrid",
    "UgridGroup",
    "Valve",
]


type Reading[Values, T] = (
    Link[Values, T]
    | Link[Values, T | None]
    | Stamped[T]
    | Stamped[T | None]
    | Stamped[None]
)
"""A heat transfer's reading: a Link to the field it reads, or a reading that is no field.

`Stamped[None]` is a reading known to be missing.
"""

type _Sourced[T] = (
    StampedWithSource[T] | StampedWithSource[T | None] | StampedWithSource[None]
)


def _reading[Values: ThrsValues, T](
    owner: Values, given: Reading[Values, T], source: str | None = None
) -> _Sourced[T]:
    """The reading `given`, or the one its Link reads from `owner`, with its source.

    A Link's reading takes its field's yard tag; a reading that is no field is
    "unknown" without a value and "calculated" with one; a reading that carries
    a source keeps it. `source` replaces the first two.
    """
    if isinstance(given, StampedWithSource):
        return given
    if isinstance(given, Stamped):
        derived = "unknown" if given.value is None else "calculated"
        return StampedWithSource.from_stamped(
            given,  # pyrefly: ignore[bad-argument-type]
            derived if source is None else source,
        )
    if source is None:
        field_name = link_path(given).split(".", 1)[0]
        fields = owner.__class__.model_fields
        if field_name in fields:
            source = fields[field_name].json_schema_extra.get("yard_tag", "unknown")  # pyrefly: ignore[missing-attribute]
        else:
            computed = owner.__class__.model_computed_fields[field_name]
            source = computed.json_schema_extra.get("yard_tag") or "calculated"  # pyrefly: ignore[missing-attribute]
    return StampedWithSource.from_stamped(given(owner), source)  # pyrefly: ignore[bad-argument-type]
