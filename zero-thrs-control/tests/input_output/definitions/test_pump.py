from datetime import UTC, datetime

from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Pump

_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _pump(on: bool, dutypoint: float) -> Pump:
    return Pump(dutypoint=Stamped.stamp(dutypoint), on=Stamped.stamp(on))


def test_start_runs_a_stopped_pump_from_the_given_minimum():
    pump = _pump(on=False, dutypoint=0.8)

    pump.start(_NOW, minimum_dutypoint=0.3)

    assert pump.on.value
    assert pump.dutypoint.value == 0.3


def test_start_keeps_the_dutypoint_of_a_running_pump():
    pump = _pump(on=True, dutypoint=0.8)

    pump.start(_NOW, minimum_dutypoint=0.3)

    assert pump.on.value
    assert pump.dutypoint.value == 0.8


def test_stop_leaves_the_pump_at_the_given_minimum():
    pump = _pump(on=True, dutypoint=0.8)

    pump.stop(_NOW, minimum_dutypoint=0.3)

    assert not pump.on.value
    assert pump.dutypoint.value == 0.3
