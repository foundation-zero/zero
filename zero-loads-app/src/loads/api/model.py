from collections import defaultdict
from collections.abc import Sequence
from itertools import combinations
from typing import Literal

import structlog
from sqlalchemy import Column, Select, Subquery, cast, literal, or_, select, text
from sqlalchemy.dialects.postgresql import ARRAY, TEXT, insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.sql.expression import ColumnElement
from sqlalchemy.sql.selectable import ScalarSelect
from strawberry import ID

from loads.registry import ALARMS, VARIABLES, AlarmDefinition, VariableDefinition

from .schema import (
    AwaRanges,
    AwsRanges,
    LoadCaseMappings,
    LoadCases,
    ReferenceValues,
    SailSets,
    SailSetsCombined,
    Thresholds,
)
from .schema import (
    Sails as SailsTable,
)
from .types import (
    AlarmType,
    AwaRange,
    AwsRange,
    CaseInput,
    LoadCase,
    ReferenceValue,
    ReferenceValueInput,
    SailType,
    Tack,
    Unit,
    VariableType,
)

logger = structlog.stdlib.get_logger("api")

ThresholdColumn = Literal["alarm_low", "warning_low", "warning_high", "alarm_high"]

REFERENCE_VALUE_ORDER = [
    "alarm_low",
    "warning_low",
    "target",
    "warning_high",
    "alarm_high",
]


async def get_loads_reference_values(
    variable_ids: list[str],
    case: CaseInput,
    thresholds: dict[str, Thresholds],
    session: AsyncSession,
) -> list[ReferenceValue]:
    """Return all reference values that match the current sails, conditions and tack."""
    mapping_lookup = create_load_case_mapping_subq(case)

    query = select(ReferenceValues).where(
        ReferenceValues.variable_id.in_(variable_ids),
        ReferenceValues.tack == case.tack.value,
        ReferenceValues.load_case_id == mapping_lookup.scalar_subquery(),
    )

    result = await session.execute(query)
    references = {
        str(reference.variable_id): reference for reference in result.scalars().all()
    }
    if not references:
        logger.info(
            "No reference values found for case",
            awa_range=case.awa_range.value,
            aws_range=case.aws_range.value,
            tack=case.tack.value,
            sailset=case.sailset,
        )

    return [
        merge_reference_value(
            variable_id, references.get(variable_id), thresholds.get(variable_id)
        )
        for variable_id in dict.fromkeys(variable_ids)
        if variable_id in references or variable_id in thresholds
    ]


async def get_thresholds(
    session: AsyncSession, variable_ids: Sequence[str] | None = None
) -> dict[str, Thresholds]:
    query = select(Thresholds)
    filtered_query = (
        query
        if variable_ids is None
        else query.where(Thresholds.variable_id.in_(variable_ids))
    )
    result = await session.execute(filtered_query)
    return {
        str(variable_thresholds.variable_id): variable_thresholds
        for variable_thresholds in result.scalars().all()
    }


def merge_reference_value(
    variable_id: str,
    reference: ReferenceValues | ReferenceValueInput | None,
    variable_thresholds: Thresholds | None,
) -> ReferenceValue:
    """Take each threshold from the reference value, or from the variable thresholds where it is empty."""

    def threshold(column: ThresholdColumn) -> float | None:
        override = getattr(reference, column, None)
        return (
            override
            if override is not None
            else getattr(variable_thresholds, column, None)
        )

    return ReferenceValue(
        id=ID(variable_id),
        alarm_low=threshold("alarm_low"),
        warning_low=threshold("warning_low"),
        target=getattr(reference, "target", None),
        warning_high=threshold("warning_high"),
        alarm_high=threshold("alarm_high"),
    )


def reference_value_order_problems(reference_value: ReferenceValue) -> list[str]:
    values = [
        (column, value)
        for column in REFERENCE_VALUE_ORDER
        if (value := getattr(reference_value, column)) is not None
    ]
    return [
        f"{lower} {lower_value:g} is above {higher} {higher_value:g}"
        for (lower, lower_value), (higher, higher_value) in combinations(values, 2)
        if lower_value > higher_value
    ]


async def get_load_case(
    case: CaseInput,
    session: AsyncSession,
) -> LoadCase | None:
    """Return the load case that matches the current sails and conditions."""
    mapping_lookup = create_load_case_mapping_subq(case)

    query = select(LoadCases).where(LoadCases.id == mapping_lookup.scalar_subquery())

    result = await session.execute(query)
    load_case = result.scalar_one_or_none()

    if load_case is None:
        return None

    return LoadCase(
        id=ID(str(load_case.id)),
        name=load_case.name,  # pyrefly: ignore[bad-argument-type]
        awa=load_case.awa,  # pyrefly: ignore[bad-argument-type]
        aws=load_case.aws,  # pyrefly: ignore[bad-argument-type]
        twa=load_case.twa,  # pyrefly: ignore[bad-argument-type]
        tws=load_case.tws,  # pyrefly: ignore[bad-argument-type]
        bsp=load_case.bsp,  # pyrefly: ignore[bad-argument-type]
        heel=load_case.heel,  # pyrefly: ignore[bad-argument-type]
    )


async def get_load_cases(session: AsyncSession) -> list[LoadCase]:
    """Return all load cases."""
    result = await session.execute(select(LoadCases))
    load_cases = result.scalars().all()

    return [
        LoadCase(
            id=ID(str(load_case.id)),
            name=load_case.name,  # pyrefly: ignore[bad-argument-type]
            awa=load_case.awa,  # pyrefly: ignore[bad-argument-type]
            aws=load_case.aws,  # pyrefly: ignore[bad-argument-type]
            twa=load_case.twa,  # pyrefly: ignore[bad-argument-type]
            tws=load_case.tws,  # pyrefly: ignore[bad-argument-type]
            bsp=load_case.bsp,  # pyrefly: ignore[bad-argument-type]
            heel=load_case.heel,  # pyrefly: ignore[bad-argument-type]
        )
        for load_case in load_cases
    ]


async def get_reference_values_by_case_ids(
    load_case_ids: Sequence[str],
    tack: Tack,
    thresholds: dict[str, Thresholds],
    session: AsyncSession,
) -> dict[str, list[ReferenceValue]]:
    """Return all reference values for a tack grouped by load-case id."""
    if not load_case_ids:
        return {}

    load_case_id_col = cast(ReferenceValues.load_case_id, TEXT)
    query = select(load_case_id_col.label("load_case_id"), ReferenceValues).where(
        load_case_id_col.in_(load_case_ids),
        ReferenceValues.tack == tack.value,
    )

    result = await session.execute(query)
    references_by_case: dict[str, dict[str, ReferenceValues]] = defaultdict(dict)
    for load_case_id, reference in result.all():
        references_by_case[str(load_case_id)][str(reference.variable_id)] = reference

    return {
        load_case_id: [
            merge_reference_value(
                variable_id,
                references_by_case[load_case_id].get(variable_id),
                thresholds.get(variable_id),
            )
            for variable_id in dict.fromkeys(
                [*references_by_case[load_case_id], *sorted(thresholds)]
            )
        ]
        for load_case_id in load_case_ids
    }


async def get_sails_by_case_ids(
    load_case_ids: Sequence[str], session: AsyncSession
) -> dict[str, list[SailType]]:
    """Return all sails grouped by load-case id."""
    if not load_case_ids:
        return {}

    load_case_id_col = cast(LoadCases.id, TEXT)
    query = (
        select(load_case_id_col.label("load_case_id"), SailsTable)
        .join(SailSets, SailSets.sail_set_id == LoadCases.sail_set_id)
        .join(SailsTable, SailsTable.id == SailSets.sail_id)
        .where(load_case_id_col.in_(load_case_ids))
    )

    result = await session.execute(query)
    grouped: dict[str, list[SailType]] = defaultdict(list)

    for load_case_id, sail in result.all():
        grouped[str(load_case_id)].append(
            SailType(
                id=sail.id,  # pyrefly: ignore[bad-argument-type]
                abbreviation=sail.abbreviation,  # pyrefly: ignore[bad-argument-type]
                position_id=sail.position_id,  # pyrefly: ignore[bad-argument-type]
                name=sail.name,  # pyrefly: ignore[bad-argument-type]
                variant_name=sail.variant_name,  # pyrefly: ignore[bad-argument-type]
            )
        )

    return grouped


async def set_loads_reference_values(
    reference_value: ReferenceValueInput,
    tack: Tack,
    sail_set: Sequence[str],
    awa_ranges: list[AwaRange],
    aws_ranges: list[AwsRange],
    session: AsyncSession,
) -> None:
    """Insert or update reference values for a variable across multiple sail sets and conditions."""
    thresholds = await get_thresholds(session, [reference_value.id])
    effective_reference_value = merge_reference_value(
        reference_value.id, reference_value, thresholds.get(reference_value.id)
    )
    if problems := reference_value_order_problems(effective_reference_value):
        raise ValueError(
            f"Invalid target or thresholds for {reference_value.id}: {'; '.join(problems)}"
        )

    load_case_subquery = create_load_case_subq(awa_ranges, aws_ranges, sail_set)

    insert_statement = insert(ReferenceValues).from_select(
        [
            ReferenceValues.load_case_id,
            ReferenceValues.variable_id,
            ReferenceValues.tack,
            ReferenceValues.alarm_low,
            ReferenceValues.warning_low,
            ReferenceValues.target,
            ReferenceValues.warning_high,
            ReferenceValues.alarm_high,
        ],
        select(
            load_case_subquery.c.id,
            literal(reference_value.id),
            literal(tack.value),
            literal(reference_value.alarm_low),
            literal(reference_value.warning_low),
            literal(reference_value.target),
            literal(reference_value.warning_high),
            literal(reference_value.alarm_high),
        ),
    )

    statement = insert_statement.on_conflict_do_update(
        index_elements=[
            ReferenceValues.load_case_id,
            ReferenceValues.tack,
            ReferenceValues.variable_id,
        ],
        set_={
            "alarm_low": insert_statement.excluded.alarm_low,
            "warning_low": insert_statement.excluded.warning_low,
            "target": insert_statement.excluded.target,
            "warning_high": insert_statement.excluded.warning_high,
            "alarm_high": insert_statement.excluded.alarm_high,
        },
    )

    await session.execute(statement)


def resolve_variable_definitions(ids: Sequence[str]) -> list[VariableDefinition]:
    return [VARIABLES[variable_id] for variable_id in ids if variable_id in VARIABLES]


def get_variables(ids: Sequence[str]) -> list[VariableType]:
    if variables := resolve_variable_definitions(ids):
        return [
            VariableType(
                id=ID(var.id),
                name=var.name,
                unit=Unit(var.unit) if var.unit else None,
                scale_min=var.scale_min,
                scale_max=var.scale_max,
                scale_min_label=var.scale_min_label,
                scale_max_label=var.scale_max_label,
            )
            for var in variables
        ]
    logger.info("No variables found for ids", variable_ids=ids)
    return []


async def get_sails(ids: Sequence[str] | None, session: AsyncSession) -> list[SailType]:
    query = (
        select(SailsTable).where(SailsTable.id.in_(ids)) if ids else select(SailsTable)
    )

    result = await session.execute(query)
    sails = result.scalars().all()

    if sails:
        return [
            SailType(
                id=sail.id,  # pyrefly: ignore[bad-argument-type]
                abbreviation=sail.abbreviation,  # pyrefly: ignore[bad-argument-type]
                position_id=sail.position_id,  # pyrefly: ignore[bad-argument-type]
                name=sail.name,  # pyrefly: ignore[bad-argument-type]
                variant_name=sail.variant_name,  # pyrefly: ignore[bad-argument-type]
            )
            for sail in sails
        ]
    logger.info("No sails found for ids", sail_ids=ids)
    return []


def get_alarms(ids: Sequence[str]) -> list[AlarmType]:
    alarms: list[AlarmDefinition] = [
        ALARMS[alarm_id] for alarm_id in ids if alarm_id in ALARMS
    ]

    if alarms:
        return [
            AlarmType(
                id=alarm.id,
                name=alarm.name,
                unit=Unit(alarm.unit),
                actual_variable_id=ID(alarm.actual_definition.id),
            )
            for alarm in alarms
        ]
    logger.info("No alarms found for ids", alarm_ids=ids)
    return []


def create_sail_set_subq(sailset: Sequence[str]) -> ScalarSelect[int]:
    """Create subquery that returns the sail set that exactly matches the current sails."""
    return (
        select(SailSetsCombined.id)
        .where(sails_exact(SailSetsCombined.sails, sailset))
        .scalar_subquery()
    )


def create_load_case_mapping_subq(case: CaseInput) -> Select[tuple[str]]:
    """Create query for a load-case mapping matching current ranges and sail set."""
    return (
        select(LoadCaseMappings.load_case_id)
        .join(AwsRanges, AwsRanges.id == LoadCaseMappings.aws_range_id)
        .where(
            LoadCaseMappings.awa_range_id == case.awa_range.value,
            AwsRanges.aws_range == text(f"'{case.aws_range.value}'::numrange"),
            LoadCaseMappings.sail_set_id == create_sail_set_subq(case.sailset),
        )
        .limit(1)
    )


def sails_exact(
    sails_column: Column[Sequence[str]], sails: Sequence[str]
) -> ColumnElement[bool]:
    """Check if the sail set exactly matches the sails provided."""
    return sails_column == cast(sorted(sails), ARRAY(TEXT))


def create_load_case_subq(
    awa_ranges: list[AwaRange], aws_ranges: list[AwsRange], sailset: Sequence[str]
) -> Subquery:
    return (
        select(LoadCases.id)
        .join(LoadCaseMappings, LoadCaseMappings.load_case_id == LoadCases.id)
        .join(AwaRanges, AwaRanges.id == LoadCaseMappings.awa_range_id)
        .join(AwsRanges, AwsRanges.id == LoadCaseMappings.aws_range_id)
        .where(
            LoadCaseMappings.sail_set_id == create_sail_set_subq(sailset),
            AwaRanges.id.in_([awa_range.value for awa_range in awa_ranges]),
            or_(
                *[
                    AwsRanges.aws_range == text(f"'{aws_range.value}'::numrange")
                    for aws_range in aws_ranges
                ]
            ),
        )
        .subquery()
    )
