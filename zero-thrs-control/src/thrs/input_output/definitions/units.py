# Per https://docs.google.com/document/d/11EGlLqZ21uHy4ICmhvPx9uKOwm0guKgWxY6-1zSQ2mQ/edit?tab=t.0#heading=h.l7ph84h61wda
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum
from types import GenericAlias, UnionType
from typing import (
    Annotated,
    Any,
    Literal,
    TypeAliasType,
    Union,
    get_args,
    get_origin,
)

from pydantic import AfterValidator, Field, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema

QUANTITY_KEYWORD = "x-quantity"


@dataclass(eq=True, frozen=True)
class UnitMeta:
    """A unit's name in the FMUs, and the quantity it measures as the Spec states it."""

    modelica_name: str
    quantity: str | None = None

    def __get_pydantic_json_schema__(
        self, schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        json_schema = handler(schema)
        if self.quantity is None:
            return json_schema
        return {**json_schema, QUANTITY_KEYWORD: self.quantity}


def _unit_for_single_annotation(annotation: Any) -> Any | None:
    if hasattr(annotation, "__pydantic_generic_metadata__"):
        return next(iter(annotation.__pydantic_generic_metadata__["args"]), None)
    return annotation


def unit_for_annotation(annotation: Any) -> Any | None:
    if isinstance(annotation, GenericAlias):
        units = set(annotation.__args__)
        if len(units) > 1:
            raise ValueError("Generic alias of annotations with different units.")
        return next(iter(units))
    if isinstance(annotation, UnionType):
        units = {
            _unit_for_single_annotation(arg)
            for arg in get_args(annotation)
            if arg is not type(None)
        }
        if len(units) > 1:
            raise ValueError("Union of annotations with different units.")
        return next(iter(units), None)

    return _unit_for_single_annotation(annotation)


def unit_meta(unit: Any) -> UnitMeta | None:
    """A unit's own meta, or else that of the unit it is built on."""
    if isinstance(unit, TypeAliasType):
        return unit_meta(unit.__value__)
    if not unit:
        return None
    own = next((meta for meta in get_args(unit) if isinstance(meta, UnitMeta)), None)
    if own is None and get_origin(unit) is Annotated:
        return unit_meta(get_args(unit)[0])
    return own


def zero_for_unit(unit: Any) -> Any:
    """The zero of a unit."""
    if unit is datetime:
        return datetime.fromtimestamp(0, UTC)
    if isinstance(unit, TypeAliasType):
        unit = unit.__value__
    if get_origin(unit) is Annotated:
        unit = get_args(unit)[0]

    if get_origin(unit) in (UnionType, Union):
        if type(None) in get_args(unit):
            return None
        return zero_for_unit(next(arg for arg in get_args(unit)))

    if unit is float:
        return 0.0
    if get_origin(unit) is Literal:
        return get_args(unit)[0]
    if isinstance(unit, type) and issubclass(unit, Enum):
        return next(e for e in unit)
    if unit is bool:
        return False
    if get_origin(unit) is tuple:
        return tuple(zero_for_unit(arg) for arg in get_args(unit))
    raise ValueError(f"Unsupported unit type: {unit}")


def validate_ratio_within_precision(value: float, tolerance: float = 1e-4) -> float:
    if value < 0 and value > -tolerance:
        return 0.0
    if value > 1 and value < 1 + tolerance:
        return 1.0
    if value < 0 or value > 1:
        raise ValueError(f"Value {value} is outside bounds.")
    return value


def validate_optional_ratio_within_precision(
    value: float | None, tolerance: float = 1e-4
) -> float | None:
    return None if value is None else validate_ratio_within_precision(value, tolerance)


def validate_nonzero_float_within_precision(
    value: float, tolerance: float = 1e-7
) -> float:
    if value < 0 and value > -tolerance:
        return 0.0
    if value < -tolerance:
        raise ValueError(f"Value {value} is outside bounds.")
    return value


SPECIFIC_HEAT_WATER = 4184  # J/(kg*K)
WATER_HEAT_TRANSFER_CONVERSION = SPECIFIC_HEAT_WATER / 60  # W/((l/min)*K)

# Properties at around 60 C, where the glycol loops operate.
SPECIFIC_HEAT_GLYCOL_20 = 3950  # J/(kg*K)
DENSITY_GLYCOL_20 = 1005  # kg/m3
GLYCOL_20_HEAT_TRANSFER_CONVERSION = (  # W/((l/min)*K), ~5% below water
    SPECIFIC_HEAT_GLYCOL_20 * DENSITY_GLYCOL_20 / 1000 / 60
)

type OptionalCelsius = Annotated[
    float | None,
    Field(ge=-273.15),
    UnitMeta(modelica_name="C", quantity="temperature"),
]
type Celsius = Annotated[
    float, Field(ge=-273.15), UnitMeta(modelica_name="C", quantity="temperature")
]
type DeltaT = Annotated[
    float, UnitMeta(modelica_name="K", quantity="temperature_difference")
]
type LMin = Annotated[float, UnitMeta(modelica_name="l_min", quantity="flow")]
type Hz = Annotated[float, Field(ge=-0.1), UnitMeta(modelica_name="Hz")]
# The validator holds a ratio between 0 and 1, which the Spec cannot read from it.
_RATIO_BOUNDS = Field(json_schema_extra={"minimum": 0, "maximum": 1})

type Ratio = Annotated[
    float,
    AfterValidator(validate_ratio_within_precision),
    _RATIO_BOUNDS,
    UnitMeta(modelica_name="ratio", quantity="ratio"),
]
type OptionalRatio = Annotated[
    float | None,
    AfterValidator(validate_optional_ratio_within_precision),
    UnitMeta(modelica_name="ratio", quantity="ratio"),
]
MINIMUM_PUMP_DUTYPOINT: Ratio = 0.1
type Dutypoint = Annotated[
    Ratio,
    Field(ge=MINIMUM_PUMP_DUTYPOINT),
    UnitMeta(modelica_name="ratio", quantity="dutypoint"),
]
type ValvePosition = Annotated[
    float,
    AfterValidator(validate_ratio_within_precision),
    _RATIO_BOUNDS,
    UnitMeta(modelica_name="ratio", quantity="valve_position"),
]
type FlowRatio = Annotated[
    float,
    AfterValidator(validate_ratio_within_precision),
    _RATIO_BOUNDS,
    UnitMeta(modelica_name="ratio", quantity="flow_ratio"),
]
type Bar = Annotated[float, Field(ge=-1), UnitMeta(modelica_name="Bar")]
type Watt = Annotated[float, UnitMeta(modelica_name="Watt", quantity="power")]
type WattMeter2 = Annotated[float, UnitMeta(modelica_name="W_m2")]
type Seconds = Annotated[float, UnitMeta(modelica_name="s", quantity="duration")]
type Joule = Annotated[float, UnitMeta(modelica_name="Joule")]
type OptionalJoule = Annotated[float | None, UnitMeta(modelica_name="Joule")]
type OnOff = Annotated[bool, UnitMeta(modelica_name="bool")]
type NoError = Annotated[bool, UnitMeta(modelica_name="bool")]
type Error = Annotated[bool, UnitMeta(modelica_name="bool")]
type Operating = Annotated[bool, UnitMeta(modelica_name="bool")]
type Empty = Annotated[bool, UnitMeta(modelica_name="bool")]
type Tuning = tuple[float, float, float]
type Overpressure = Annotated[float, UnitMeta(modelica_name="Bar")]
type Liter = Annotated[
    float, Field(ge=0), UnitMeta(modelica_name="Liter", quantity="volume")
]
type Degree = Annotated[float, Field(ge=0, le=360), UnitMeta(modelica_name="Degree")]

# The range a Parameter or setpoint of each quantity can take; a field narrows it further.
type TemperatureSetting = Annotated[Celsius, Field(ge=0, le=100)]
type TemperatureDifferenceSetting = Annotated[DeltaT, Field(gt=0, le=20)]
type FlowSetting = Annotated[LMin, Field(ge=0, le=100)]
type DurationSetting = Annotated[Seconds, Field(ge=0, le=3600)]
type PowerSetting = Annotated[Watt, Field(ge=0, le=10_000)]
type VolumeSetting = Annotated[Liter, Field(le=300)]
# The range the DHW heat pump's controller accepts, per its Modbus interface.
type HeatpumpTemperatureSetting = Annotated[Celsius, Field(ge=6, le=70)]


class TankState(Enum):
    IN_USE = "in use"
    FILLING = "filling"
    BOOSTING = "boosting"
    DISABLED = "disabled"
    NEEDS_BOOST = "needs boost"
    NEEDS_FILL = "needs fill"
    STANDBY = "standby"


class PcsMode(Enum):
    OFF = 0
    SAILING = 1
    PROPULSION = 2
    MANEUVERING = 3
    REGENERATION = 4


class AdsorptionChillerMode(Enum):
    OFF = 0
    ON = 1
    VALVE_RUN = 2
    ACTIVATION = 3


class FreeCoolingMode(Enum):
    OFF = 0
    ON = 1
    AUTO = 2


class TankControlMode(Enum):
    NONE = 0
    BOTH = 1
    COLD = 2
    HOT = 3


class PvtMode(Enum):
    IDLE = 0
    HARVESTING = 1


class PumpControlMode(Enum):
    """The Wilo `controlFunction` register (holding register 42).

    THRS control sets only the first three; the others are the generic modes
    a pump can also be set to on site, so that the AMCS reporting one back
    still reads as a known mode.
    """

    CONSTANT_SPEED = 1
    CONSTANT_DIFFERENTIAL_PRESSURE = 3
    VARIABLE_DIFFERENTIAL_PRESSURE = 4
    CONSTANT_PRESSURE = 5
    CONSTANT_TEMPERATURE = 9
    CONSTANT_DIFFERENTIAL_TEMPERATURE = 10
    INVALID = 15
