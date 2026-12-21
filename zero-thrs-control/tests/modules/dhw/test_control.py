from datetime import UTC, datetime, timedelta

import pytest

from tests.helpers.controllers import integral
from tests.modules.dhw.conftest import DhwRunner, DhwSimulation
from thrs.control.modules.dhw.control import DhwControl, DhwParameters, TanksController
from thrs.control.modules.dhw.io import (
    DhwControlValues,
    DhwSensorValues,
    DhwSimulationInputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.units import TankState


async def test_filling_flow(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    # start run with flow through drives and dc, no consumption
    simulation_inputs_no_consumption = simulation_inputs.model_copy(
        update={
            "dhw_hotwater_demand": simulation_inputs.dhw_hotwater_demand.model_copy(
                update={"flow": Stamped.stamp(0)}
            )
        }
    )
    runner.update_simulation_inputs(simulation_inputs_no_consumption)

    sensor_values, _control_values, controller_state = runner.run(30)
    assert isinstance(sensor_values, DhwSensorValues)

    # filling flows
    assert controller_state.dhw_drives_flow_controller.enabled
    assert controller_state.dhw_dc_flow_controller.enabled

    assert sensor_values.dhw_flow_drives.flow.value > 0.1
    assert sensor_values.dhw_flow_dc.flow.value > 0.1

    # filling only through drives
    simulation_inputs_no_drives = simulation_inputs.model_copy(
        update={
            "dhw_drives_supply": simulation_inputs.dhw_drives_supply.model_copy(
                update={"flow": Stamped.stamp(0)}
            )
        }
    )
    runner.update_simulation_inputs(simulation_inputs_no_drives)

    sensor_values, _control_values, controller_state = runner.run(60)

    assert not control.dhw_drives_flow_controller.enabled()
    assert control.dhw_dc_flow_controller.enabled()

    assert isinstance(sensor_values, DhwSensorValues)
    assert sensor_values.dhw_flow_drives.flow.value == pytest.approx(0.0, abs=0.01)
    assert sensor_values.dhw_flow_dc.flow.value > 0.1


def test_controller_state_carries_parameters_and_mode(
    runner: DhwRunner, control: DhwControl
):
    control.update_parameters(
        control.parameters.model_copy(update={"minimum_tank_level": 2})
    )

    _sensor_values, _control_values, controller_state = runner.run(1)

    assert controller_state.parameters == control.parameters
    assert controller_state.control_mode == control.mode


@pytest.mark.parametrize("overpressure", [0.1, 0.2, 0.3, 0.5])
def test_filling_level(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
    overpressure: float,
):
    # start run with flow through drives and dc, no consumption
    simulation_inputs_no_consumption = simulation_inputs.model_copy(
        update={
            "dhw_hotwater_demand": simulation_inputs.dhw_hotwater_demand.model_copy(
                update={"flow": Stamped.stamp(0)}
            ),
            "dhw_freshwater_supply": simulation_inputs.dhw_freshwater_supply.model_copy(
                update={"overpressure": Stamped.stamp(overpressure)}
            ),
        }
    )
    runner.update_simulation_inputs(simulation_inputs_no_consumption)

    # run until tank1 start filling
    sensor_values, *_ = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            controller_state.dhw_tanks_controller.tank1_state.value
            == TankState.FILLING.value
        ),
        within=timedelta(minutes=1),
    )

    # run until tank1 is full
    sensor_values, *_ = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            controller_state.dhw_tanks_controller.tank1_state.value
            != TankState.FILLING.value
        ),
        within=timedelta(minutes=30),
    )

    assert sensor_values.dhw_level_tank1.level.value == pytest.approx(
        control.parameters.maximum_tank_level, abs=10
    )


def test_boosting_transitions(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    # all tanks full and ht available
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )

    sensor_values, *_ = runner.run(150)

    assert isinstance(control, DhwControl)
    assert isinstance(control._tanks_controller, TanksController)
    assert control._tanks_controller.boosting
    assert control.mode.is_boosting_high_temperature
    assert isinstance(sensor_values, DhwSensorValues)
    assert sensor_values.dhw_flow_boosting.flow.value > 0.1
    assert (
        sensor_values.dhw_temperature_boosting_supply.temperature.value
        < sensor_values.dhw_temperature_boosting_return.temperature.value
    )

    # filling and no ht available (switch to heat pump)
    simulation_inputs_no_ht = simulation_inputs.model_copy(
        update={
            "dhw_consumers_supply": simulation_inputs.dhw_consumers_supply.model_copy(
                update={"flow": Stamped.stamp(0)}
            )
        }
    )
    runner.update_simulation_inputs(simulation_inputs_no_ht)
    sensor_values, *_ = runner.run(120)

    assert control._tanks_controller.boosting
    assert control.mode.is_boosting_heatpump
    assert isinstance(sensor_values, DhwSensorValues)
    assert sensor_values.dhw_flow_boosting.flow.value == pytest.approx(25, abs=0.5)
    assert (
        sensor_values.dhw_temperature_boosting_supply.temperature.value
        < sensor_values.dhw_temperature_boosting_return.temperature.value
    )

    # all tanks at temperature
    control.update_parameters(
        control.parameters.model_copy(
            update={"minimum_tank_temperature": 10, "maximum_tank_temperature": 10}
        )
    )
    sensor_values, *_ = runner.run(120)

    assert not control._tanks_controller.boosting
    assert control.mode.is_boosting_idle
    assert isinstance(sensor_values, DhwSensorValues)
    assert sensor_values.dhw_flow_boosting.flow.value == pytest.approx(0.0, abs=0.1)


def test_boosting_falls_back_to_heatpump_when_ht_disabled(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    # all tanks full and ht available, but ht boosting is not permitted
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
                "ht_boosting_enabled": False,
            }
        )
    )

    sensor_values, *_ = runner.run(240)

    assert control._tanks_controller.boosting
    assert control.mode.is_boosting_heatpump
    assert isinstance(sensor_values, DhwSensorValues)
    assert sensor_values.dhw_flow_boosting.flow.value == pytest.approx(25, abs=0.2)

    # permitting ht boosting again hands boosting back to the preferred source
    control.update_parameters(
        control.parameters.model_copy(update={"ht_boosting_enabled": True})
    )
    sensor_values, *_ = runner.run(120)

    assert control.mode.is_boosting_high_temperature


def test_boosting_stays_idle_when_all_sources_disabled(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    # all tanks full and ht available, so boosting starts from high temperature
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )
    runner.run(120)

    assert control.mode.is_boosting_high_temperature

    control.update_parameters(
        control.parameters.model_copy(
            update={"ht_boosting_enabled": False, "heatpump_boosting_enabled": False}
        )
    )

    # the machine must settle in idle and not flip-flop back into a boosting mode
    modes = []
    _, control_values, _ = runner.tick()
    for _ in range(120):
        _, control_values, _ = runner.tick()
        modes.append(control.mode.boosting_mode)

    assert all(mode == "idle" for mode in modes)

    # demand persists, but the tank controller may no longer act on it
    assert control._tanks_controller.boost_demand
    assert not control._tanks_controller.boosting
    assert all(
        valve.setpoint.value == 0.0
        for valve in [
            control_values.dhw_switch_tank1_boosting_supply,
            control_values.dhw_switch_tank1_boosting_return,
            control_values.dhw_switch_tank2_boosting_supply,
            control_values.dhw_switch_tank2_boosting_return,
            control_values.dhw_switch_tank3_boosting_supply,
            control_values.dhw_switch_tank3_boosting_return,
        ]
    )


def test_boosting_tank_reports_needs_boost_while_unauthorised(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    # tanks fill up and need a boost, but no source is permitted to supply it
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
                "ht_boosting_enabled": False,
                "heatpump_boosting_enabled": False,
            }
        )
    )

    _, _, controller_state = runner.run(120)

    assert control.mode.is_boosting_idle
    assert control._tanks_controller.boost_demand
    assert TankState.NEEDS_BOOST.value in [
        controller_state.dhw_tanks_controller.tank1_state.value,
        controller_state.dhw_tanks_controller.tank2_state.value,
        controller_state.dhw_tanks_controller.tank3_state.value,
    ]
    assert TankState.BOOSTING.value not in [
        controller_state.dhw_tanks_controller.tank1_state.value,
        controller_state.dhw_tanks_controller.tank2_state.value,
        controller_state.dhw_tanks_controller.tank3_state.value,
    ]


def test_boosting_pump_held_until_boosting_loop_open(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )

    # run up to the tick the machine commits to boosting
    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.is_boosting
        ),
        within=timedelta(minutes=5),
    )

    # while the boosting valves travel the pump must not be driven
    while not control._boosting_loop_open(runner.tick()[0]):
        assert (
            control._current_values.dhw_pump.dutypoint.value
            == control.parameters.minimum_pump_dutypoint
        )
        assert not control.dhw_pump_flow_controller.enabled()

    sensor_values, *_ = runner.run(120)

    assert sensor_values is not None
    assert control.dhw_pump_flow_controller.enabled()
    assert sensor_values.dhw_flow_boosting.flow.value > 0.1


def test_pump_minimum_dutypoint_follows_parameters(parameters: DhwParameters):
    control = DhwControl(parameters, datetime.now)
    pump = control.dhw_pump_flow_controller

    pump(None)
    assert pump._pid.output_limits == (parameters.minimum_pump_dutypoint, 1.0)

    control.update_parameters(
        parameters.model_copy(update={"minimum_pump_dutypoint": 0.4})
    )
    pump(None)
    assert pump._pid.output_limits == (0.4, 1.0)


def test_pump_flow_setpoint_follows_boosting_source(parameters: DhwParameters):
    control = DhwControl(parameters, datetime.now)
    controller = control.dhw_pump_flow_controller

    control._state = "boosting_heatpump"
    controller(None)  # syncs the setpoint getter
    assert controller.setpoint == parameters.heatpump_flow_setpoint

    control._state = "boosting_high_temperature"
    controller(None)
    assert controller.setpoint == parameters.ht_boosting_flow_setpoint


def test_minimum_pump_dutypoint_rejects_below_pump_floor(
    parameters: DhwParameters,
):
    with pytest.raises(ValueError, match=r"greater than or equal to 0\.1"):
        DhwParameters(**{**parameters.model_dump(), "minimum_pump_dutypoint": 0.05})  # pyrefly: ignore[bad-argument-type]


class _Clock:
    def __init__(self, start: datetime):
        self._now = start

    def __call__(self) -> datetime:
        return self._now

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)


def _read_heatpump(sensor_values: DhwSensorValues, clock: _Clock) -> None:
    """zero-termodinamica's bridge reads the heat pump, off, now."""
    sensor_values.dhw_heatpump = sensor.Heatpump(
        on=Stamped(value=False, timestamp=clock())
    )


def _drive_heatpump_boosting_heat(
    sensor_values: DhwSensorValues, flow: float, delta: float
):
    # Open only the heatpump source valve so the computed dhw_heatpump heat is
    # non-zero. The heatpump heats the return, so heat into the tank is positive
    # when boosting_return exceeds boosting_supply.
    sensor_values.dhw_switch_heatpump.position_rel.value = 1.0
    sensor_values.dhw_switch_high_temperature.position_rel.value = 0.0
    sensor_values.dhw_switch_low_temperature.position_rel.value = 0.0
    sensor_values.dhw_flow_boosting.flow.value = flow
    sensor_values.dhw_temperature_boosting_supply.temperature.value = 45.0
    sensor_values.dhw_temperature_boosting_return.temperature.value = 45.0 + delta


def test_boosting_stall_grace_suppresses_check(parameters: DhwParameters):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = DhwControl(parameters, clock)
    sensor_values = DhwSensorValues.initial()  # heatpump heat reads zero (valves shut)
    control._state = "boosting_heatpump"
    control._boosting_entered_at = clock()

    # No heat transfer, but still inside the startup grace -> not stalled.
    clock.advance(parameters.boosting_startup_grace - 1)
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")
    assert control._boosting_shortfall_since is None


def test_boosting_stall_trips_after_window(
    parameters: DhwParameters,
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = DhwControl(parameters, clock)
    sensor_values = DhwSensorValues.initial()
    control._state = "boosting_heatpump"
    control._boosting_entered_at = clock()

    clock.advance(parameters.boosting_startup_grace + 1)
    # First shortfall observation after grace starts the debounce timer.
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")
    assert control._boosting_shortfall_since is not None

    clock.advance(parameters.boosting_stall_window / 2)
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")

    clock.advance(parameters.boosting_stall_window)
    assert control._boosting_stalled(sensor_values, "boosting_heatpump")
    assert control._boosting_shortfall_since is None


def test_boosting_stall_debounce_resets_on_recovery(parameters: DhwParameters):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = DhwControl(parameters, clock)
    sensor_values = DhwSensorValues.initial()
    control._state = "boosting_heatpump"
    control._boosting_entered_at = clock()
    clock.advance(parameters.boosting_startup_grace + 1)

    # Shortfall builds partway through the window...
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")
    clock.advance(parameters.boosting_stall_window / 2)
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")

    # ...then heat recovers, resetting the debounce.
    _drive_heatpump_boosting_heat(sensor_values, flow=25, delta=5)
    assert not control._boosting_stalled(sensor_values, "boosting_heatpump")
    assert control._boosting_shortfall_since is None

    # A fresh shortfall must run the full window again, not the leftover.
    recovered = DhwSensorValues.initial()
    assert not control._boosting_stalled(recovered, "boosting_heatpump")
    clock.advance(parameters.boosting_stall_window / 2)
    assert not control._boosting_stalled(recovered, "boosting_heatpump")
    clock.advance(parameters.boosting_stall_window)
    assert control._boosting_stalled(recovered, "boosting_heatpump")


def test_boosting_stall_locks_out_boosting_tank_for_its_source(
    parameters: DhwParameters,
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = DhwControl(parameters, clock)
    sensor_values = DhwSensorValues.initial()
    boosting_tank = control._tanks_controller._tanks[2]
    control._tanks_controller._boosting_tank = boosting_tank
    control._state = "boosting_high_temperature"
    control._boosting_entered_at = clock()
    clock.advance(parameters.boosting_startup_grace + 1)

    control._lock_out_stalled_boosting_tank(sensor_values)
    clock.advance(parameters.boosting_stall_window / 2)
    control._lock_out_stalled_boosting_tank(sensor_values)
    assert control._tanks_controller._boost_lockout_until == {}

    clock.advance(parameters.boosting_stall_window)
    control._lock_out_stalled_boosting_tank(sensor_values)
    assert control._tanks_controller._boost_lockout_until == {
        (boosting_tank, "boosting_high_temperature"): clock()
        + timedelta(seconds=parameters.boosting_stall_lockout)
    }


def test_control_loop_aborts_stalled_heatpump_boost(parameters: DhwParameters):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    fast = parameters.model_copy(
        update={
            "ht_boosting_enabled": False,
            "heatpump_boosting_enabled": True,
            "boosting_startup_grace": 3,
            "boosting_stall_window": 3,
            "boosting_stall_lockout": 100,
        }
    )
    control = DhwControl(fast, clock)
    sensor_values = DhwSensorValues.initial()
    # tank1 hot+full (kept in use), tank2 full+cold (boosts), tank3 empty. The
    # boosting loop sensor valves stay shut, so heat transfer reads zero.
    sensor_values.dhw_temperature_tank1.temperature.value = 60
    sensor_values.dhw_temperature_tank2.temperature.value = 20
    sensor_values.dhw_temperature_tank3.temperature.value = 0
    sensor_values.dhw_level_tank1.level.value = 250
    sensor_values.dhw_level_tank2.level.value = 250
    sensor_values.dhw_level_tank3.level.value = 10

    modes = []
    for _ in range(20):
        _read_heatpump(sensor_values, clock)
        control.control(sensor_values)
        modes.append(control.mode.boosting_mode)
        clock.advance(1)

    assert "boosting_heatpump" in modes  # it did start boosting the cold tank
    assert control.mode.is_boosting_idle  # and gave up once it stalled
    assert control._tanks_controller._in_boost_lockout(
        control._tanks_controller._tanks[1], "boosting_heatpump"
    )
    assert control._current_values.dhw_switch_heatpump.setpoint.value == 0.0


def test_boosting_stall_window_rejects_negative(parameters: DhwParameters):
    with pytest.raises(ValueError, match=r"greater than or equal to 0"):
        DhwParameters(**{**parameters.model_dump(), "boosting_stall_window": -1})  # pyrefly: ignore[bad-argument-type]


def _stalling_ht_control(
    parameters: DhwParameters, clock: _Clock, heatpump_boosting_enabled: bool
) -> DhwControl:
    fast = parameters.model_copy(
        update={
            "ht_boosting_enabled": True,
            "heatpump_boosting_enabled": heatpump_boosting_enabled,
            "boosting_startup_grace": 3,
            "boosting_stall_window": 3,
            "boosting_stall_lockout": 100,
        }
    )
    return DhwControl(fast, clock)


def _ht_stall_sensor_values(tank2_temperature: float) -> DhwSensorValues:
    # The HT primary side passes the start gate, but the boosting loop sensor
    # valves stay shut, so heat transfer to the tank reads zero.
    sensor_values = DhwSensorValues.initial()
    sensor_values.consumers_temperature_dhw_supply.temperature.value = 70
    sensor_values.consumers_flow_dhw.flow.value = 10
    sensor_values.dhw_temperature_tank1.temperature.value = 60
    sensor_values.dhw_temperature_tank2.temperature.value = tank2_temperature
    sensor_values.dhw_temperature_tank3.temperature.value = 30
    sensor_values.dhw_level_tank1.level.value = 250
    sensor_values.dhw_level_tank2.level.value = 250
    sensor_values.dhw_level_tank3.level.value = 250
    return sensor_values


def _run_ticks(
    control: DhwControl,
    sensor_values: DhwSensorValues,
    clock: _Clock,
    ticks: int,
    read_heatpump: bool = True,
) -> list[tuple[str, int | None]]:
    tanks = control._tanks_controller._tanks
    history = []
    for _ in range(ticks):
        if read_heatpump:
            _read_heatpump(sensor_values, clock)
        control.control(sensor_values)
        boosting_tank = control._tanks_controller.boosting_tank
        history.append(
            (
                control.mode.boosting_mode,
                tanks.index(boosting_tank) if boosting_tank is not None else None,
            )
        )
        clock.advance(1)
    return history


def _first_stall_tick(history: list[tuple[str, int | None]]) -> int:
    return next(i for i, entry in enumerate(history) if entry != history[0])


@pytest.mark.parametrize("heatpump_boosting_enabled", [False, True])
def test_ht_stall_moves_ht_boosting_to_another_tank(
    parameters: DhwParameters, heatpump_boosting_enabled: bool
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled)
    # tank1 hot (in use), tank3 the hottest cold tank, tank2 also cold.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=20)

    history = _run_ticks(control, sensor_values, clock, 20)

    assert history[0] == ("boosting_high_temperature", 2)
    stall = _first_stall_tick(history)
    # Same tick, same source, no idle or heatpump tick in between, and tank2 gets
    # a full startup grace and stall window before it stalls too.
    grace_and_window = int(
        control.parameters.boosting_startup_grace
        + control.parameters.boosting_stall_window
    )
    assert (
        history[stall : stall + grace_and_window]
        == [("boosting_high_temperature", 1)] * grace_and_window
    )


def test_ht_stall_falls_back_to_heatpump_on_the_same_tank(parameters: DhwParameters):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled=True)
    # Only tank3 needs boosting.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=60)

    history = _run_ticks(control, sensor_values, clock, 10)

    assert history[0] == ("boosting_high_temperature", 2)
    assert history[_first_stall_tick(history)] == ("boosting_heatpump", 2)

    # HT is preferred again as soon as another tank can take it.
    sensor_values.dhw_temperature_tank2.temperature.value = 20
    assert _run_ticks(control, sensor_values, clock, 1) == [
        ("boosting_high_temperature", 1)
    ]


@pytest.mark.parametrize("reading_age", [None, 31])
def test_heatpump_boosting_waits_for_a_recent_reading(
    parameters: DhwParameters, reading_age: int | None
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled=True)
    # As above, but zero-termodinamica's bridge has not read the heat pump, or
    # not recently.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=60)
    if reading_age is not None:
        _read_heatpump(sensor_values, clock)
        clock.advance(reading_age)

    history = _run_ticks(control, sensor_values, clock, 10, read_heatpump=False)

    assert history[0] == ("boosting_high_temperature", 2)
    assert all(mode != "boosting_heatpump" for mode, _ in history)


def test_heatpump_boosting_continues_after_its_reading_goes_stale(
    parameters: DhwParameters,
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled=True)
    # Only tank3 needs boosting; the heatpump delivers heat, so it doesn't stall.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=60)
    _drive_heatpump_boosting_heat(sensor_values, flow=25, delta=5)
    assert _run_ticks(control, sensor_values, clock, 10)[-1] == ("boosting_heatpump", 2)

    # The bridge stops reading, but leaving would stop the water pump while the
    # heat pump may still run.
    history = _run_ticks(control, sensor_values, clock, 40, read_heatpump=False)

    assert history == [("boosting_heatpump", 2)] * 40


def test_heatpump_gets_a_full_grace_after_taking_over_a_stalled_ht_tank(
    parameters: DhwParameters,
):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled=True)
    # Only tank3 needs boosting.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=60)

    history = _run_ticks(control, sensor_values, clock, 20)

    takeover = _first_stall_tick(history)
    grace_and_window = int(
        control.parameters.boosting_startup_grace
        + control.parameters.boosting_stall_window
    )
    assert (
        history[takeover : takeover + grace_and_window]
        == [("boosting_heatpump", 2)] * grace_and_window
    )
    assert history[takeover + grace_and_window] == ("idle", None)


def test_ht_stall_idles_until_lockout_expires(parameters: DhwParameters):
    clock = _Clock(datetime(2026, 1, 1, tzinfo=UTC))
    control = _stalling_ht_control(parameters, clock, heatpump_boosting_enabled=False)
    # Only tank3 needs boosting.
    sensor_values = _ht_stall_sensor_values(tank2_temperature=60)

    history = _run_ticks(control, sensor_values, clock, 20)

    assert history[0] == ("boosting_high_temperature", 2)
    assert history[-1] == ("idle", None)
    assert (
        control._tanks_controller.boost_candidate("boosting_high_temperature") is None
    )
    assert (
        control._current_controller_state.dhw_tanks_controller.tank3_state.value
        == TankState.NEEDS_BOOST.value
    )

    clock.advance(control.parameters.boosting_stall_lockout)
    assert _run_ticks(control, sensor_values, clock, 1) == [
        ("boosting_high_temperature", 2)
    ]


def test_switching_boosting_source_continues_the_pump_from_its_dutypoint(
    control: DhwControl,
    runner: DhwRunner,
    simulation_inputs: DhwSimulationInputs,
):
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )
    _, high_temperature_values, _ = runner.run(150)
    assert control.mode.is_boosting_high_temperature
    high_temperature_dutypoint = high_temperature_values.dhw_pump.dutypoint.value
    assert 0.2 < high_temperature_dutypoint < 0.9

    runner.update_simulation_inputs(
        simulation_inputs.model_copy(
            update={
                "dhw_consumers_supply": simulation_inputs.dhw_consumers_supply.model_copy(
                    update={"flow": Stamped.stamp(0)}
                )
            }
        )
    )
    _, _, heatpump_state = runner.tick()

    assert control.mode.is_boosting_heatpump
    assert heatpump_state.dhw_pump_flow_controller.enabled.value
    assert integral(heatpump_state.dhw_pump_flow_controller) == pytest.approx(
        high_temperature_dutypoint
    )
    assert runner.mode_transitions(lambda mode: mode.boosting_mode) == [
        "idle",
        "boosting_high_temperature",
        "boosting_heatpump",
    ]


def test_engaging_while_idle_stops_the_heatpump(
    control: DhwControl, runner: DhwRunner, simulation: DhwSimulation
):
    at_temperature = control.parameters.model_copy(
        update={"minimum_tank_temperature": 10, "maximum_tank_temperature": 10}
    )
    applied = DhwControlValues.initial()
    applied.dhw_heatpump.on = Stamped.stamp(True)

    runner.engage(DhwControl(at_temperature, simulation.time, applied))
    _, control_values, _ = runner.tick()

    assert not control_values.dhw_heatpump.on.value
    assert runner.mode_transitions(lambda mode: mode.boosting_mode) == ["idle"]


def test_engaging_while_filling_continues_from_the_applied_values(
    control: DhwControl,
    runner: DhwRunner,
    simulation: DhwSimulation,
    simulation_inputs: DhwSimulationInputs,
):
    runner.update_simulation_inputs(
        simulation_inputs.model_copy(
            update={
                "dhw_hotwater_demand": simulation_inputs.dhw_hotwater_demand.model_copy(
                    update={"flow": Stamped.stamp(0)}
                )
            }
        )
    )
    _, applied, _ = runner.run(30)

    runner.engage(DhwControl(control.parameters, simulation.time, applied))
    _, _, controller_state = runner.tick()

    assert controller_state.dhw_drives_flow_controller.enabled.value
    assert integral(controller_state.dhw_drives_flow_controller) == pytest.approx(
        applied.dhw_flowcontrol_drives.setpoint.value
    )
    assert controller_state.dhw_dc_flow_controller.enabled.value
    assert integral(controller_state.dhw_dc_flow_controller) == pytest.approx(
        applied.dhw_flowcontrol_dc.setpoint.value
    )


def test_engaging_while_boosting_continues_from_the_applied_pump_dutypoint(
    control: DhwControl, runner: DhwRunner, simulation: DhwSimulation
):
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )
    runner.run_until(
        lambda *_: control.mode.is_boosting_high_temperature,
        within=timedelta(minutes=5),
    )
    _, applied, _ = runner.run(120)
    assert applied.dhw_pump.on.value

    runner.engage(DhwControl(control.parameters, simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert control_values.dhw_pump.on.value
    assert controller_state.dhw_pump_flow_controller.enabled.value
    assert integral(controller_state.dhw_pump_flow_controller) == pytest.approx(
        applied.dhw_pump.dutypoint.value
    )
    assert runner.mode_transitions(lambda mode: mode.boosting_mode) == [
        "idle",
        "boosting_high_temperature",
    ]


def test_engaging_while_boosting_starts_a_stopped_pump_from_its_minimum_dutypoint(
    control: DhwControl, runner: DhwRunner, simulation: DhwSimulation
):
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )
    runner.run_until(
        lambda *_: control.mode.is_boosting_high_temperature,
        within=timedelta(minutes=5),
    )
    _, applied, _ = runner.run(120)
    applied.dhw_pump.on = Stamped.stamp(False)
    applied.dhw_pump.dutypoint = Stamped.stamp(0.6)

    runner.engage(DhwControl(control.parameters, simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert control_values.dhw_pump.on.value
    assert controller_state.dhw_pump_flow_controller.enabled.value
    assert integral(controller_state.dhw_pump_flow_controller) == pytest.approx(
        control.parameters.minimum_pump_dutypoint
    )
    assert runner.mode_transitions(lambda mode: mode.boosting_mode) == [
        "idle",
        "boosting_high_temperature",
    ]


def test_pump_stopped_by_a_closed_boosting_loop_restarts_from_its_minimum_dutypoint(
    control: DhwControl,
    runner: DhwRunner,
):
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "minimum_tank_level": 2,
                "maximum_tank_level": 10,
                "full_level_lower_band": 5,
            }
        )
    )
    sensor_values, running_values, _ = runner.run(150)
    assert sensor_values is not None
    assert control.mode.is_boosting_high_temperature
    assert (
        running_values.dhw_pump.dutypoint.value
        > control.parameters.minimum_pump_dutypoint + 0.05
    )

    # A valve feedback dropping out is beyond the FMU, so this tick bypasses it.
    closed_loop_sensor_values = sensor_values.model_copy(deep=True)
    closed_loop_sensor_values.dhw_switch_high_temperature.position_rel = Stamped.stamp(
        0.0
    )
    stopped_values, _ = control.control(closed_loop_sensor_values)
    assert stopped_values.dhw_pump.on.value is False
    assert (
        stopped_values.dhw_pump.dutypoint.value
        == control.parameters.minimum_pump_dutypoint
    )

    _, restarted_values, restarted_state = runner.tick()

    assert restarted_values.dhw_pump.on.value is True
    assert integral(restarted_state.dhw_pump_flow_controller) == pytest.approx(
        control.parameters.minimum_pump_dutypoint
    )
    assert runner.mode_transitions(lambda mode: mode.boosting_mode) == [
        "idle",
        "boosting_high_temperature",
    ]
