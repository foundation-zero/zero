from datetime import timedelta
from pathlib import Path

import pytest

from thrs.simulation.fmu import Fmu

_TEST_FMU_PATH = str(
    Path(__file__).resolve().parent.parent.parent
    / "src/thrs/simulation/models/XRGTestModel/FMUInterfaceTester_MECS_regular.fmu"
)


def test_fmu():
    with Fmu(_TEST_FMU_PATH) as fmu:
        outputs = fmu.tick({"r": 1.0}, timedelta(seconds=1))
        assert outputs["T_Raum_degC"] > -271.15
        assert fmu.solver_time == pytest.approx(1)

        outputs = fmu.tick({"r": 1.0}, timedelta(seconds=2))
        assert outputs["T_Raum_degC"] > -271.15
        assert fmu.solver_time == pytest.approx(3)


def test_reentered_fmu_starts_from_the_state_of_a_fresh_one():
    fmu = Fmu(_TEST_FMU_PATH)

    with fmu:
        fresh_outputs = [fmu.tick({"r": 1.0}, timedelta(seconds=1)) for _ in range(10)]
    with fmu:
        other_outputs = [fmu.tick({"r": 2.0}, timedelta(seconds=1)) for _ in range(10)]
    with fmu:
        reentered_outputs = [
            fmu.tick({"r": 1.0}, timedelta(seconds=1)) for _ in range(10)
        ]

    assert other_outputs != fresh_outputs
    assert reentered_outputs == fresh_outputs
