from collections.abc import Callable
from dataclasses import dataclass
from operator import attrgetter
from typing import cast

from pydantic.fields import FieldInfo

from loads.sensors import LoadsModel, sail_system
from loads.sensors.units import VariableMeta
from loads.util import camel_to_kebab, hyphenize


@dataclass
class VariableDefinition:
    id: str
    name: str
    unit: str
    scale_min: float | None
    scale_max: float | None
    scale_min_label: str | None
    scale_max_label: str | None


@dataclass
class SensorVariable(VariableDefinition):
    """A variable the loads app reads its actual for from an MQTT topic."""

    topic: str
    payload_key: str | None
    get_actual: Callable[[LoadsModel], float | None]


@dataclass
class AlarmDefinition:
    id: str
    name: str
    topic: str
    get_active: Callable[[LoadsModel], bool | None]
    get_actual: Callable[[LoadsModel], float | None]
    get_threshold: Callable[[LoadsModel], float | None]
    unit: str
    actual_definition: SensorVariable


def _variable_id(model: type[LoadsModel], field: str, meta: VariableMeta) -> str:
    return (
        meta.technical_name
        or f"{camel_to_kebab(model.__name__)}-{hyphenize(meta.name or field)}"
    )


def _payload_key(field_info: FieldInfo) -> str | None:
    alias = field_info.validation_alias
    return alias if isinstance(alias, str) else None


def _actual_variable_ids_by_name(model: type[LoadsModel]) -> dict[str, str]:
    return {
        hyphenize(meta.name or field): _variable_id(model, field, meta)
        for field, field_info in model.model_fields.items()
        if (meta := model.extract_variable_meta(field, field_info.metadata))
        and meta.type == "actual"
    }


def _build_loads_model_variable_definitions(
    model: type[LoadsModel],
) -> list[SensorVariable]:
    def _variable_definition(
        field: str, field_info: FieldInfo, meta: VariableMeta
    ) -> SensorVariable:
        return SensorVariable(
            id=_variable_id(model, field, meta),
            name=model.field_display_name(field, field_info.metadata),
            topic=model.TOPIC,
            payload_key=_payload_key(field_info),
            get_actual=attrgetter(field),
            unit=cast(str, meta.unit),
            scale_min=meta.scale_min,
            scale_max=meta.scale_max,
            scale_min_label=meta.scale_min_label,
            scale_max_label=meta.scale_max_label,
        )

    return [
        _variable_definition(field, field_info, variable_meta)
        for field, field_info in model.model_fields.items()
        if (variable_meta := model.extract_variable_meta(field, field_info.metadata))
        and variable_meta.type == "actual"
    ]


def _lookup_variable_definition_by_id(
    variable_definitions: list[SensorVariable], variable_id: str
) -> SensorVariable:
    try:
        return next(vd for vd in variable_definitions if vd.id == variable_id)
    except StopIteration:
        raise ValueError(
            f"No variable definition found for id: {variable_id}"
        ) from None


def _build_sail_system_alarm_definitions(
    model: type[LoadsModel],
    variable_definitions: list[SensorVariable],
) -> list[AlarmDefinition]:
    function_id = camel_to_kebab(model.__name__)
    actual_variable_ids = _actual_variable_ids_by_name(model)

    def _lookup_variable_definition(alarm: str, actual_name: str) -> SensorVariable:
        try:
            return _lookup_variable_definition_by_id(
                variable_definitions, actual_variable_ids[actual_name]
            )
        except (KeyError, ValueError) as e:
            raise ValueError(
                f"No variable definition found for alarm {alarm} with actual: {actual_name}"
            ) from e

    def _lookup_threshold_getter(
        alarm_field: str,
    ) -> Callable[[LoadsModel], float | None]:
        thresholds = [
            field
            for field, field_info in model.model_fields.items()
            if (
                threshold_meta := model.extract_variable_meta(
                    field, field_info.metadata
                )
            )
            and threshold_meta.type == "alarm_threshold"
            and threshold_meta.threshold_for is not None
            and threshold_meta.threshold_for == alarm_field
        ]

        if len(thresholds) > 1:
            raise ValueError(
                f"Multiple thresholds for alarm field '{alarm_field}' "
                f"in {model.__name__}: "
                f"thresholds={thresholds}"
            )

        threshold_field = thresholds[0] if thresholds else None

        if threshold_field is None:
            return lambda _model_instance: None

        return attrgetter(threshold_field)

    def _lookup_value_meta(alarm_field: str, value_field: str) -> VariableMeta:
        value_field_info = model.model_fields.get(value_field)
        value_meta = value_field_info and model.extract_variable_meta(
            value_field, value_field_info.metadata
        )
        if not value_meta or not value_meta.unit:
            raise ValueError(
                f"Alarm field '{alarm_field}' in {model.__name__} takes its value from "
                f"'{value_field}', which is not a field with a unit"
            )
        return value_meta

    def _alarm_definition(
        field: str,
        field_info: FieldInfo,
        variable_meta: VariableMeta,
        actual_definition: SensorVariable,
    ) -> AlarmDefinition:
        value_field = variable_meta.value_from
        return AlarmDefinition(
            id=f"{function_id}-{hyphenize(f'{variable_meta.name}')}",
            name=model.field_display_name(field, field_info.metadata),
            topic=model.TOPIC,
            get_active=attrgetter(field),
            get_actual=attrgetter(value_field)
            if value_field
            else actual_definition.get_actual,
            get_threshold=_lookup_threshold_getter(field),
            unit=cast(str, _lookup_value_meta(field, value_field).unit)
            if value_field
            else actual_definition.unit,
            actual_definition=actual_definition,
        )

    return [
        _alarm_definition(field, field_info, variable_meta, actual_definition)
        for field, field_info in model.model_fields.items()
        if (variable_meta := model.extract_variable_meta(field, field_info.metadata))
        and variable_meta.alarm_for
        and variable_meta.alarm_for_field
        and (
            actual_definition := _lookup_variable_definition(
                field, variable_meta.alarm_for_field
            )
        )
    ]


SAIL_SYSTEM_MODELS: list[type[LoadsModel]] = [
    sail_system.PrimaryWinchPs,
    sail_system.PrimaryWinchSb,
    sail_system.AftWinchPs,
    sail_system.AftWinchSb,
    sail_system.BladeAdjuster,
    sail_system.BladeCunningham,
    sail_system.BladeSheetFeederPs,
    sail_system.BladeSheetFeederSb,
    sail_system.BladeTweakerPs,
    sail_system.BladeTweakerSb,
    sail_system.CodeZeroTack,
    sail_system.A2Tack,
    sail_system.Mast,
    sail_system.MainCheckstay,
    sail_system.MainCunningham,
    sail_system.MainHalyard,
    sail_system.MainOuthaul,
    sail_system.MainPreventer,
    sail_system.MainRunnerSb,
    sail_system.MainRunnerPs,
    sail_system.MainSheet,
    sail_system.MainTraveller,
    sail_system.MainVang,
    sail_system.MizzenCheckstay,
    sail_system.MizzenCunningham,
    sail_system.MizzenHalyard,
    sail_system.MizzenHeadsailTackAdjuster,
    sail_system.MizzenOuthaul,
    sail_system.MizzenPreventer,
    sail_system.MizzenRunnerPs,
    sail_system.MizzenRunnerSb,
    sail_system.MizzenSheet,
    sail_system.MizzenVang,
    sail_system.StaysailSheetFeederPs,
    sail_system.StaysailSheetFeederSb,
    sail_system.StaysailStayAdjuster,
]

SENSOR_VARIABLES: dict[str, SensorVariable] = {
    variable.id: variable
    for model in SAIL_SYSTEM_MODELS
    for variable in _build_loads_model_variable_definitions(model)
}


def _rigging_load(variable_id: str, name: str, scale_max: float) -> VariableDefinition:
    return VariableDefinition(
        id=variable_id,
        name=name,
        unit="tonne",
        scale_min=0,
        scale_max=scale_max,
        scale_min_label=None,
        scale_max_label=None,
    )


# The rigging loads fiber optics measures. The loads dashboards read their actuals from the MQTT
# GraphQL API; their names, gauge ranges and references stay here.
_RIGGING_LOADS = [
    _rigging_load("fiber-optic-main-v1-ps", "V1 PT", 85),
    _rigging_load("fiber-optic-main-v1-sb", "V1 SB", 85),
    _rigging_load("fiber-optic-main-d1-ps", "D1 PT", 43),
    _rigging_load("fiber-optic-main-d1-sb", "D1 SB", 43),
    _rigging_load("fiber-optic-mizzen-v1-ps", "V1 PT", 47),
    _rigging_load("fiber-optic-mizzen-v1-sb", "V1 SB", 47),
    _rigging_load("fiber-optic-mizzen-d1-ps", "D1 PT", 25),
    _rigging_load("fiber-optic-mizzen-d1-sb", "D1 SB", 25),
    _rigging_load("fiber-optic-mizzen-forestay", "Forestay", 31),
]

VARIABLES: dict[str, VariableDefinition] = {
    **SENSOR_VARIABLES,
    **{variable.id: variable for variable in _RIGGING_LOADS},
}
ALARMS = {
    alarm.id: alarm
    for model in SAIL_SYSTEM_MODELS
    for alarm in _build_sail_system_alarm_definitions(
        model,
        list(SENSOR_VARIABLES.values()),
    )
}
