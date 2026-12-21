import pytest

from tests.helpers.clock import Clock
from thrs.control.modules.drives.control import DrivesControl, DrivesParameters
from thrs.control.modules.drives.io import DrivesSensorValues
from thrs.control.modules.thrusters.control import ThrustersControl, ThrustersParameters
from thrs.control.modules.thrusters.io import ThrustersSensorValues
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve


def _flows(aft: float, fwd: float) -> ThrustersSensorValues:
    sensor_values = ThrustersSensorValues.initial()
    sensor_values.thrusters_flow_aft.flow = Stamped.stamp(aft)
    sensor_values.thrusters_flow_fwd.flow = Stamped.stamp(fwd)
    return sensor_values


def test_all_valves_active(thrusters_control: ThrustersControl):
    thrusters_control._activate_pump(ThrustersSensorValues.initial())

    thrusters_control.thrusters_aft_flow_controller.set_active(True)
    thrusters_control.thrusters_fwd_flow_controller.set_active(True)
    thrusters_control.thrusters_flow_balance.enable()
    thrusters_control.thrusters_aft_flow_controller.setpoint = 20.0
    thrusters_control.thrusters_fwd_flow_controller.setpoint = 30.0

    thrusters_control.thrusters_flow_balance.step(_flows(10.0, 31.0))

    assert (
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value > 0
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value < 1
    )
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value > 0


def test_no_valves_active(thrusters_control: ThrustersControl):
    thrusters_control._activate_pump(ThrustersSensorValues.initial())

    thrusters_control.thrusters_aft_flow_controller.setpoint = 20.0
    thrusters_control.thrusters_fwd_flow_controller.setpoint = 30.0

    thrusters_control.thrusters_flow_balance.step(_flows(10.0, 31.0))

    assert (
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value == 0
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value == 0
    )
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value == 0.1


def test_inactive_valves(thrusters_control: ThrustersControl):
    thrusters_control._activate_pump(ThrustersSensorValues.initial())

    thrusters_control.thrusters_fwd_flow_controller.set_active(True)
    thrusters_control.thrusters_flow_balance.enable()

    thrusters_control.thrusters_aft_flow_controller.setpoint = 20.0
    thrusters_control.thrusters_fwd_flow_controller.setpoint = 30.0

    thrusters_control.thrusters_flow_balance.step(_flows(0, 29.0))

    assert (
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value
        == thrusters_control.parameters.flowcontrol_minimum_opening
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value > 0
    )
    assert thrusters_control.thrusters_pump_controller.setpoint == 30.0
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value > 0

    thrusters_control.thrusters_fwd_flow_controller.set_active(False)

    thrusters_control.thrusters_flow_balance.step(_flows(0, 29.0))

    assert (
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value
        == thrusters_control.parameters.flowcontrol_minimum_opening
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value
        == thrusters_control.parameters.flowcontrol_minimum_opening
    )
    assert thrusters_control.thrusters_pump_controller.setpoint == 0.0
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value == 0.1


def test_the_flow_balance_opens_the_only_active_valve_fully_over_a_stale_controller():
    clock = Clock()
    control = ThrustersControl(ThrustersParameters(), clock)
    control._activate_pump(ThrustersSensorValues.initial())
    aft = control.thrusters_aft_flow_controller
    fwd = control.thrusters_fwd_flow_controller
    aft.set_active(True)
    fwd.set_active(True)
    control.thrusters_flow_balance.enable()
    aft.setpoint = 10.0
    fwd.setpoint = 10.0
    # The fwd valve gets too little flow, so its controller opens further
    for _ in range(30):
        clock.advance(1)
        control.thrusters_flow_balance.step(_flows(12.0, 2.0))
    aft_output = aft.values().output.value
    fwd_output = fwd.values().output.value
    assert aft_output is not None
    assert fwd_output is not None
    assert fwd_output > aft_output
    valves = control._current_values
    assert valves.thrusters_flowcontrol_fwd.setpoint.value == pytest.approx(Valve.OPEN)
    assert valves.thrusters_flowcontrol_aft.setpoint.value == pytest.approx(
        aft_output + Valve.OPEN - fwd_output
    )

    fwd.set_active(False)
    clock.advance(1)
    control.thrusters_flow_balance.step(_flows(12.0, 0.0))

    assert valves.thrusters_flowcontrol_aft.setpoint.value == pytest.approx(Valve.OPEN)
    assert (
        valves.thrusters_flowcontrol_fwd.setpoint.value
        == control.parameters.flowcontrol_minimum_opening
    )


def test_the_flow_balance_holds_every_valve_at_the_inactive_opening_and_still_runs_the_pump_without_an_active_valve():
    clock = Clock()
    control = ThrustersControl(ThrustersParameters(), clock)
    control._activate_pump(ThrustersSensorValues.initial())
    control.thrusters_flow_balance.enable()
    clock.advance(1)

    control.thrusters_flow_balance.step(_flows(3.0, 4.0))

    values = control._current_values
    minimum_opening = control.parameters.flowcontrol_minimum_opening
    assert values.thrusters_flowcontrol_aft.setpoint.value == minimum_opening
    assert values.thrusters_flowcontrol_fwd.setpoint.value == minimum_opening
    assert values.thrusters_pump1.dutypoint == Stamped(
        value=control.thrusters_pump_controller.values().output.value,
        timestamp=clock.now,
    )


def test_the_flow_balance_pump_counts_only_the_active_branches_and_holds_the_others_at_the_inactive_opening():
    clock = Clock()
    control = DrivesControl(DrivesParameters(flowcontrol_minimum_opening=0.35), clock)
    control.drives_pumps.activate()
    control.drives_aft_flow_controller.set_active(True)
    control.drives_flow_balance.enable()
    sensor_values = DrivesSensorValues.initial()
    sensor_values.drives_flow_propdrive_aft1.flow = Stamped.stamp(5.0)
    sensor_values.drives_flow_propdrive_aft2.flow = Stamped.stamp(3.0)
    sensor_values.drives_flow_propdrive_fwd1.flow = Stamped.stamp(2.0)
    sensor_values.drives_flow_propdrive_fwd2.flow = Stamped.stamp(2.0)
    clock.advance(1)

    control.drives_flow_balance.step(sensor_values)

    pump_values = control.drives_pump_controller_propulsion.values()
    assert (
        pump_values.target.value == DrivesParameters().propulsion_drives_flow_setpoint
    )
    assert pump_values.measurement.value == 8.0
    assert (
        control._current_values.drives_flowcontrol_propdrive_fwd.setpoint.value == 0.35
    )
