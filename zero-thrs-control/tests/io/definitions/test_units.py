from datetime import UTC, datetime
from typing import Annotated

from pydantic import Field

from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.units import (
    Celsius,
    Dutypoint,
    PcsMode,
    Ratio,
    unit_for_annotation,
    unit_meta,
    zero_for_unit,
)


def test_unit_for_annotation_stamped():
    class Data(ThrsValues):
        a: Stamped[Ratio]

    assert unit_for_annotation(Data.model_fields["a"].annotation) == Ratio


def test_unit_for_annotation_union_alias():
    class Data(ThrsValues):
        a: Stamped[Ratio]

    assert unit_for_annotation(Data.model_fields["a"].annotation) == Ratio


def test_unit_for_annotation_optional_stamped():
    class Data(ThrsValues):
        a: Stamped[Ratio] | None = None

    assert unit_for_annotation(Data.model_fields["a"].annotation) == Ratio


def test_zero_for_unit_float():
    assert zero_for_unit(float) == 0.0


def test_zero_for_unit_float_alias():
    assert zero_for_unit(Ratio) == 0.0


def test_zero_for_enum():
    assert zero_for_unit(PcsMode) == PcsMode.OFF


def test_zero_for_a_time_is_the_epoch():
    assert zero_for_unit(datetime) == datetime.fromtimestamp(0, UTC)


def test_initial_for_unnested():
    class Data(ThrsValues):
        a: float
        b: Ratio
        c: PcsMode

    initial = Data.initial()
    assert initial.a == 0.0
    assert initial.b == 0.0
    assert initial.c == PcsMode.OFF.value


def test_unit_meta_of_a_bounded_unit_is_that_of_the_unit():
    assert unit_meta(Annotated[Celsius, Field(ge=0, le=100)]) == unit_meta(Celsius)


def test_unit_meta_of_a_type_built_on_another_keeps_its_own():
    assert unit_meta(Dutypoint) != unit_meta(Ratio)
    assert unit_meta(Dutypoint).quantity == "dutypoint"  # pyrefly: ignore[missing-attribute]
