from datetime import UTC, datetime
from typing import Annotated, Any, ClassVar, Self

from pydantic import (
    ModelWrapValidatorHandler,
    SerializationInfo,
    SerializerFunctionWrapHandler,
    ValidationInfo,
    model_serializer,
    model_validator,
)

from thrs.input_output.base import Stamped, ThrsValues, field_meta
from thrs.input_output.definitions.units import (
    MINIMUM_PUMP_DUTYPOINT,
    AdsorptionChillerMode,
    Celsius,
    DeltaT,
    Dutypoint,
    FreeCoolingMode,
    OnOff,
    PumpControlMode,
    Ratio,
    TankControlMode,
)
from thrs.input_output.definitions.wire_context import is_actuated, is_commanded


class Pump(ThrsValues):
    @model_validator(mode="wrap")
    @classmethod
    def _read_actuated(
        cls,
        values: Any,
        handler: ModelWrapValidatorHandler[Self],
        info: ValidationInfo,
    ) -> Self:
        if not isinstance(values, dict):
            return handler(values)

        if is_actuated(info.context):
            for field, actuated_key in (
                ("Dutypoint", "CC_DutyPoint"),
                ("On", "CC_OnOff"),
                ("ControlMode", "CC_ControlMode"),
            ):
                if actuated_key in values:
                    values[field] = values.pop(actuated_key)
                elif field in values:
                    values.pop(field)
        elif is_commanded(info.context) and any(
            key in values for key in ("CC_DutyPoint", "CC_OnOff", "CC_ControlMode")
        ):
            raise ValueError("CC_ keys are not valid for commanded values")

        return handler(values)

    # pydantic takes a serializer's return annotation as the schema of its output: without
    # one, the spec keeps the model's own schema.
    @model_serializer(mode="wrap")
    def _write_actuated(  # pyrefly: ignore[unannotated-return]
        self, handler: SerializerFunctionWrapHandler, info: SerializationInfo
    ):
        data = handler(self)
        if is_actuated(info.context):
            for key, actuated_key in (
                ("Dutypoint", "CC_DutyPoint"),
                ("On", "CC_OnOff"),
                ("ControlMode", "CC_ControlMode"),
            ):
                if key in data:
                    value = data.pop(key)
                    if value["Value"] is not None:
                        data[actuated_key] = value
        return data

    dutypoint: Annotated[
        Stamped[Dutypoint], field_meta(initial_value=MINIMUM_PUMP_DUTYPOINT)
    ]
    on: Stamped[OnOff]
    control_mode: Annotated[
        Stamped[PumpControlMode | None], field_meta(included_in_fmu=False)
    ] = Stamped(value=None, timestamp=datetime.fromtimestamp(0, UTC))

    def start(
        self,
        timestamp: datetime,
        minimum_dutypoint: Dutypoint = MINIMUM_PUMP_DUTYPOINT,
    ) -> None:
        """Turns the pump on, from the minimum duty point unless it is already running."""
        if not self.on.value:
            self.dutypoint = Stamped(value=minimum_dutypoint, timestamp=timestamp)
        self.on = Stamped(value=True, timestamp=timestamp)

    def stop(
        self,
        timestamp: datetime,
        minimum_dutypoint: Dutypoint = MINIMUM_PUMP_DUTYPOINT,
    ) -> None:
        """Turns the pump off at the minimum duty point, which it restarts from."""
        self.on = Stamped(value=False, timestamp=timestamp)
        self.dutypoint = Stamped(value=minimum_dutypoint, timestamp=timestamp)


class Valve(ThrsValues):
    CLOSED: ClassVar = 0.0
    OPEN: ClassVar = 1.0

    SWITCH_B: ClassVar = 0.0
    SWITCH_A: ClassVar = 1.0

    MIXING_B_TO_AB: ClassVar = 0.0
    MIXING_A_TO_AB: ClassVar = 1.0

    setpoint: Stamped[Ratio]
    """
    The setpoint of the valve, represented as a ratio between 0 and 1.

    Valve Conventions:
        - 2-Way Switch or Flow Control Valve:
            - 0: Closed
            - 1: Open
        - 3-Way Switch Valve:
            - 0: Flow from AB to B
            - 1: Flow from AB to A
        - Mixing Valve:
            - 0: Flow from B to AB
            - 1: Flow from A to AB
    """

    @model_validator(mode="wrap")
    @classmethod
    def _read_actuated(
        cls,
        values: Any,
        handler: ModelWrapValidatorHandler[Self],
        info: ValidationInfo,
    ) -> Self:
        if not isinstance(values, dict):
            return handler(values)

        if is_actuated(info.context):
            if "CC_Setpoint" in values:
                values["Setpoint"] = values.pop("CC_Setpoint")
            elif "Setpoint" in values:
                # Remove plain Setpoint when reading actuated (it's the setpoint request, not the actual setpoint)
                values.pop("Setpoint")
        elif is_commanded(info.context) and "CC_Setpoint" in values:
            # Actuated keys belong to the AMCS receive flow, not to commands.
            raise ValueError("CC_Setpoint is not valid for commanded values")

        return handler(values)

    # pydantic takes a serializer's return annotation as the schema of its output: without
    # one, the spec keeps the model's own schema.
    @model_serializer(mode="wrap")
    def _write_actuated(  # pyrefly: ignore[unannotated-return]
        self, handler: SerializerFunctionWrapHandler, info: SerializationInfo
    ):
        data = handler(self)
        if is_actuated(info.context):
            for key in ("Setpoint", "setpoint"):
                if key in data:
                    data["CC_Setpoint"] = data.pop(key)
                    break
        return data


class Pcm(ThrsValues):
    on: Stamped[OnOff]


class AdsorptionChiller(ThrsValues):
    enable: Stamped[OnOff]
    mode: Stamped[AdsorptionChillerMode]
    cooling_setpoint: Annotated[Stamped[Celsius], field_meta(initial_value=17.0)]
    free_cooling_mode: Annotated[
        Stamped[FreeCoolingMode],
        field_meta(included_in_fmu=False, initial_value=FreeCoolingMode.AUTO.value),
    ]
    available_seawater_temperature: Annotated[
        Stamped[Celsius], field_meta(included_in_fmu=False, initial_value=20.0)
    ]
    available_hot_temperature: Annotated[
        Stamped[Celsius], field_meta(initial_value=20.0)
    ]
    available_cold_temperature: Annotated[
        Stamped[Celsius], field_meta(initial_value=20.0)
    ]
    cold_minimum: Annotated[Stamped[Celsius], field_meta(initial_value=15.0)]
    hot_minimum: Annotated[Stamped[Celsius], field_meta(initial_value=53.0)]
    cold_hysteresis: Annotated[Stamped[DeltaT], field_meta(initial_value=2.0)]
    hot_hysteresis: Annotated[Stamped[DeltaT], field_meta(initial_value=2.0)]
    tank_control_mode: Annotated[
        Stamped[TankControlMode],
        field_meta(included_in_fmu=False, initial_value=TankControlMode.BOTH.value),
    ]


class HeatPump(ThrsValues):
    on: Stamped[OnOff]
    temperature_setpoint: Annotated[Stamped[Celsius], field_meta(initial_value=50.0)]

    @model_validator(mode="wrap")
    @classmethod
    def _read_termodinamica(
        cls,
        values: Any,
        handler: ModelWrapValidatorHandler[Self],
        info: ValidationInfo,
    ) -> Self:
        """To and from the AMCS means to and from zero-termodinamica's bridge.

        The values are in its shape: a Command holds plain values, the actuated values
        come with its readings, stamped once for the whole message. A missing or null
        value fails validation.
        """
        if not isinstance(values, dict):
            return handler(values)

        if is_actuated(info.context):
            timestamp = values.get("TimeStamp")
        elif is_commanded(info.context):
            # A Command carries no TimeStamp, so it is stamped when it arrives
            timestamp = datetime.now(UTC)
        else:
            return handler(values)

        return handler(
            {
                "on": {"Value": values.get("power"), "TimeStamp": timestamp},
                "temperature_setpoint": {
                    "Value": values.get("setpoint_temperature"),
                    "TimeStamp": timestamp,
                },
            }
        )

    # pydantic takes a serializer's return annotation as the schema of its output: without
    # one, the spec keeps the model's own schema.
    @model_serializer(mode="wrap")
    def _write_termodinamica(  # pyrefly: ignore[unannotated-return]
        self, handler: SerializerFunctionWrapHandler, info: SerializationInfo
    ):
        if is_actuated(info.context):
            return {
                "power": int(self.on.value),
                "setpoint_temperature": self.temperature_setpoint.value,
                "TimeStamp": min(
                    self.on.timestamp, self.temperature_setpoint.timestamp
                ),
            }
        if is_commanded(info.context):
            return {
                "power": self.on.value,
                "setpoint_temperature": self.temperature_setpoint.value,
            }
        return handler(self)


__all__ = ["AdsorptionChiller", "HeatPump", "Pcm", "Pump", "Valve"]
