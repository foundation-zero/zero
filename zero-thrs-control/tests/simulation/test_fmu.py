from datetime import timedelta
from pathlib import Path

import pytest
from fmpy.fmi2 import FMU2Slave
from structlog.testing import capture_logs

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


def test_fmu_whose_terminate_fails_is_freed_and_starts_fresh_when_reentered(
    monkeypatch: pytest.MonkeyPatch,
):
    fmu = Fmu(_TEST_FMU_PATH)
    with fmu:
        fresh_outputs = [fmu.tick({"r": 1.0}, timedelta(seconds=1)) for _ in range(3)]

    def failing_terminate(_: FMU2Slave) -> None:
        raise RuntimeError("terminate failed")

    freed: list[FMU2Slave] = []
    free_instance = FMU2Slave.freeInstance

    def recording_free_instance(instance: FMU2Slave) -> None:
        freed.append(instance)
        free_instance(instance)

    monkeypatch.setattr(FMU2Slave, "terminate", failing_terminate)
    monkeypatch.setattr(FMU2Slave, "freeInstance", recording_free_instance)
    with pytest.raises(RuntimeError, match="terminate failed"), fmu:
        fmu.tick({"r": 2.0}, timedelta(seconds=1))
    monkeypatch.undo()

    assert len(freed) == 1
    assert fmu.solver_time == 0.0
    with fmu:
        reentered_outputs = [
            fmu.tick({"r": 1.0}, timedelta(seconds=1)) for _ in range(3)
        ]
    assert reentered_outputs == fresh_outputs


def test_fmu_reports_its_own_error_when_terminate_then_fails(
    monkeypatch: pytest.MonkeyPatch,
):
    def failing_terminate(_: FMU2Slave) -> None:
        raise RuntimeError("terminate failed")

    freed: list[FMU2Slave] = []
    free_instance = FMU2Slave.freeInstance

    def recording_free_instance(instance: FMU2Slave) -> None:
        freed.append(instance)
        free_instance(instance)

    def step_then_fail() -> None:
        with Fmu(_TEST_FMU_PATH) as fmu:
            fmu.tick({"r": 1.0}, timedelta(seconds=1))
            raise ValueError("step failed")

    monkeypatch.setattr(FMU2Slave, "terminate", failing_terminate)
    monkeypatch.setattr(FMU2Slave, "freeInstance", recording_free_instance)
    with capture_logs() as logs, pytest.raises(ValueError, match="step failed"):
        step_then_fail()

    assert len(freed) == 1
    assert {
        "event": "Terminating the FMU failed after an earlier error",
        "log_level": "error",
        "exc_info": True,
    } in logs


def test_fmu_frees_an_instance_whose_setup_fails(monkeypatch: pytest.MonkeyPatch):
    def failing_set_real(*_: object) -> None:
        raise RuntimeError("setReal failed")

    freed: list[FMU2Slave] = []
    free_instance = FMU2Slave.freeInstance

    def recording_free_instance(instance: FMU2Slave) -> None:
        freed.append(instance)
        free_instance(instance)

    monkeypatch.setattr(FMU2Slave, "setReal", failing_set_real)
    monkeypatch.setattr(FMU2Slave, "freeInstance", recording_free_instance)
    with (
        pytest.raises(RuntimeError, match="setReal failed"),
        Fmu(_TEST_FMU_PATH) as fmu,
    ):
        fmu.tick({"r": 1.0}, timedelta(seconds=1))

    assert len(freed) == 1
