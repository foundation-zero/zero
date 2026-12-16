from datetime import UTC, datetime, timedelta

import pytest

from thrs.control.controllers import (
    FlowBalanceController,
    PcmChargeController,
    PidController,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions import control, sensor
from thrs.input_output.definitions.controllers import (
    PcmChargeControllerValues,
    PcmChargingState,
)
from thrs.input_output.definitions.units import (
    WATER_HEAT_TRANSFER_CONVERSION,
    LMin,
    Ratio,
)

FLOW = 5.0


def _heat_exchanger(
    supply: float, module: float, flow: float = FLOW
) -> sensor.HeatTransferDevice:
    return sensor.HeatTransferDevice.from_sensors(
        temperature_supply=Stamped.stamp(supply),
        temperature_return=Stamped.stamp(module),
        flow=Stamped.stamp(flow),
        heat_transfer_conversion=WATER_HEAT_TRANSFER_CONVERSION,
        temperature_supply_source="",
        temperature_return_source="",
        flow_source="",
    )


def test_charging_when_heat_below_negative_deadband():
    heat_device = _heat_exchanger(supply=70.0, module=50.0)

    controller = PcmChargeController(datetime.now)
    controller(heat_device)

    controller_values = controller.values()

    assert controller_values.charging_state.value == PcmChargingState.CHARGING.value


def test_discharging_when_heat_above_deadband():
    heat_device = _heat_exchanger(supply=50.0, module=70.0)

    controller = PcmChargeController(datetime.now)
    controller(heat_device)

    controller_values = controller.values()

    assert controller_values.charging_state.value == PcmChargingState.DISCHARGING.value


# ~0.7 W at nominal flow, well within the 100 W deadband
@pytest.mark.parametrize("module", [70.002, 69.998])
def test_idle_within_deadband(module: float):
    heat_device = _heat_exchanger(supply=70.0, module=module)

    controller = PcmChargeController(datetime.now)
    controller(heat_device)

    controller_values = controller.values()

    assert controller_values.charging_state.value == PcmChargingState.IDLE.value


def test_idle_at_zero_flow_despite_temperature_difference():
    heat_device = _heat_exchanger(supply=70.0, module=50.0, flow=0.0)

    controller = PcmChargeController(datetime.now)
    controller(heat_device)

    controller_values = controller.values()

    assert controller_values.charging_state.value == PcmChargingState.IDLE.value


def test_module_computed_field_idle_by_default():
    charge_controller = PcmChargeControllerValues.initial()

    assert charge_controller.charging_state.value == PcmChargingState.IDLE.value
    assert charge_controller.charge.value is None


class _Clock:
    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        return self.now

    def tick(self) -> None:
        self.now += timedelta(seconds=1)


def test_the_flow_balancer_opens_the_only_active_valve_fully_over_a_stale_controller():
    clock = _Clock()
    valves = [
        control.Valve(setpoint=Stamped.stamp(control.Valve.OPEN)),
        control.Valve(setpoint=Stamped.stamp(control.Valve.OPEN)),
    ]
    controllers = [
        PidController[Ratio, LMin](
            initial=0.5,
            setpoint=10,
            tuning=(0.01, 0.001, 0),
            time_fn=clock,
            start_from=lambda valve=valve: valve.setpoint.value,
        )
        for valve in valves
    ]
    balancer = FlowBalanceController(valves, controllers, clock)
    balancer.enable([True, True])
    # The second valve gets too little flow, so its controller opens further
    for _ in range(30):
        clock.tick()
        balancer([12, 2])
    first_output, second_output = (
        controller.values().output.value for controller in controllers
    )
    assert first_output is not None
    assert second_output is not None
    assert second_output > first_output

    balancer.set_active_valves([True, False])
    clock.tick()
    balancer([12, 0])

    assert valves[0].setpoint.value == pytest.approx(control.Valve.OPEN)
    assert valves[1].setpoint.value == control.Valve.CLOSED


def test_the_flow_balancer_pump_counts_only_the_flow_of_the_active_branches():
    clock = _Clock()
    valves = [
        control.Valve(setpoint=Stamped.stamp(control.Valve.OPEN)),
        control.Valve(setpoint=Stamped.stamp(0.2)),
    ]
    controllers = [
        PidController[Ratio, LMin](
            initial=0.5,
            setpoint=10,
            tuning=(0.01, 0.001, 0),
            time_fn=clock,
            start_from=lambda valve=valve: valve.setpoint.value,
        )
        for valve in valves
    ]
    pump = control.Pump(on=Stamped.stamp(True), dutypoint=Stamped.stamp(0.5))
    pump_controller = PidController[Ratio, LMin](
        initial=0.5,
        setpoint=0,
        tuning=(0.01, 0.001, 0),
        time_fn=clock,
        start_from=lambda: pump.dutypoint.value,
    )
    balancer = FlowBalanceController(
        valves, controllers, clock, pump, pump_controller, inactive_opening=lambda: 0.2
    )
    balancer.enable([True, False])

    clock.tick()
    balancer([8, 4])

    pump_values = pump_controller.values()
    assert pump_values.target.value == 10
    assert pump_values.measurement.value == 8
