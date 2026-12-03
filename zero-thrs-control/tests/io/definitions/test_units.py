from datetime import UTC, datetime

import pytest

from thrs.input_output.base import Stamped, ThrsValues
from thrs.input_output.definitions.units import (
    PcsMode,
    Ratio,
    unit_for_annotation,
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


@pytest.mark.parametrize(
    ("register", "mode"),
    [
        (0, PcsMode.OFF),
        (1, PcsMode.SAILING),
        (2, PcsMode.PROPULSION),
        (3, PcsMode.MANEUVERING),
        (4, PcsMode.REGENERATION),
    ],
)
def test_the_pcs_mode_reads_the_propeller_mode_register(register: int, mode: PcsMode):
    assert PcsMode(register) == mode
