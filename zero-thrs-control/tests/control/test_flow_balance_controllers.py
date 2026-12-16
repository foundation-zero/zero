from thrs.control.modules.thrusters.control import ThrustersControl
from thrs.control.modules.thrusters.io import ThrustersSensorValues
from thrs.input_output.base import Stamped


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
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value == 0
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value > 0
    )
    assert thrusters_control.thrusters_pump_controller.setpoint == 30.0
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value > 0

    thrusters_control.thrusters_fwd_flow_controller.set_active(False)

    thrusters_control.thrusters_flow_balance.step(_flows(0, 29.0))

    assert (
        thrusters_control._current_values.thrusters_flowcontrol_aft.setpoint.value == 0
    )
    assert (
        thrusters_control._current_values.thrusters_flowcontrol_fwd.setpoint.value == 0
    )
    assert thrusters_control.thrusters_pump_controller.setpoint == 0.0
    assert thrusters_control._current_values.thrusters_pump1.dutypoint.value == 0.1
