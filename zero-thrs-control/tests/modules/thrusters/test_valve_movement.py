from datetime import UTC, datetime, timedelta

import pytest

from thrs.control.modules.thrusters.control import ThrustersControl
from thrs.control.modules.thrusters.io import (
    ThrustersSensorValues,
    ThrustersSimulationInputs,
    ThrustersSimulationOutputs,
)
from thrs.orchestration.simulation import Simulation
from thrs.simulation.fmu import Fmu


def test_valve_movement(
    thrusters_fmu: Fmu,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    simulation = Simulation(
        ThrustersSensorValues,
        ThrustersSimulationOutputs,
        thrusters_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=45),
    )

    control_values, _ = control.initial()

    result = simulation.tick(control_values)

    control_values.thrusters_switch_recovery.setpoint.value = 0

    result = simulation.tick(control_values)

    assert control_values.thrusters_switch_recovery.setpoint.value == 0
    assert (
        result.sensor_values.thrusters_switch_recovery.position_rel.value
        == pytest.approx(0.5, abs=0.01)
    )

    result = simulation.tick(control_values)

    assert control_values.thrusters_switch_recovery.setpoint.value == 0
    assert (
        result.sensor_values.thrusters_switch_recovery.position_rel.value
        == pytest.approx(0, abs=0.01)
    )
