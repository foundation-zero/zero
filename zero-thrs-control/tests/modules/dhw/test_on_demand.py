from datetime import UTC, datetime, timedelta

import pytest

from tests.modules.dhw.conftest import DhwRunner
from tests.modules.dhw.test_control import (
    _boost_with_heatpump,
    _boosting_modes,
    _flow_through_heatpump,
)
from thrs.control.modules.dhw.control import (
    DhwAlarms,
    DhwControl,
    DhwControllerState,
    DhwParameters,
)
from thrs.control.modules.dhw.io import (
    DhwControlValues,
    DhwSensorValues,
    DhwSimulationInputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.simulation import (
    Boundary,
    FlowBoundary,
    HvacExchanger,
    OverpressureTemperatureBoundary,
)
from thrs.input_output.definitions.units import TankState

_TANKS = (1, 2, 3)
_OPEN_TANK = {
    "inlet": 0.0,
    "outlet": 1.0,
    "boosting_supply": 1.0,
    "boosting_return": 1.0,
}
_CLOSED_TANK = dict.fromkeys(_OPEN_TANK, 0.0)


def _update_parameters(control: DhwControl, **update: object) -> None:
    control.update_parameters(control.parameters.model_copy(update=update))


def _tank_valves(control_values: DhwControlValues, tank: int) -> dict[str, float]:
    return {
        valve: getattr(control_values, f"dhw_switch_tank{tank}_{valve}").setpoint.value
        for valve in _OPEN_TANK
    }


def _inlets_commanded(control_values: DhwControlValues) -> list[float]:
    return [_tank_valves(control_values, tank)["inlet"] for tank in _TANKS]


def _levels(sensor_values: DhwSensorValues) -> list[float]:
    return [
        sensor_values.dhw_level_tank1.level.value,
        sensor_values.dhw_level_tank2.level.value,
        sensor_values.dhw_level_tank3.level.value,
    ]


def _water_leaving_the_tanks(sensor_values: DhwSensorValues) -> float:
    return sensor_values.dhw_temperature_boosting_supply.temperature.value


def _filling_modes(runner: DhwRunner) -> list[str]:
    return runner.mode_transitions(lambda mode: mode.filling_mode)


def _tank_states(controller_state: DhwControllerState) -> list[str]:
    tanks_controller = controller_state.dhw_tanks_controller
    return [
        TankState(state.value).value
        for state in (
            tanks_controller.tank1_state,
            tanks_controller.tank2_state,
            tanks_controller.tank3_state,
        )
    ]


def _without_recovered_heat(
    simulation_inputs: DhwSimulationInputs,
) -> DhwSimulationInputs:
    """Fresh water of 8 °C that no exchanger warms on its way to the tanks."""
    return simulation_inputs.model_copy(
        update={
            "dhw_freshwater_supply": OverpressureTemperatureBoundary(
                temperature=Stamped.stamp(8), overpressure=Stamped.stamp(0.1)
            ),
            "dhw_dc_supply": Boundary(
                temperature=Stamped.stamp(8), flow=Stamped.stamp(60)
            ),
            "dhw_drives_supply": Boundary(
                temperature=Stamped.stamp(8), flow=Stamped.stamp(35)
            ),
            "dhw_adsorption_supply": Boundary(
                temperature=Stamped.stamp(8), flow=Stamped.stamp(45)
            ),
            "dhw_hvac_exchanger": HvacExchanger(
                heat_flow=Stamped.stamp(0), maximum_temperature=Stamped.stamp(35)
            ),
        }
    )


@pytest.fixture
def on_demand(
    control: DhwControl, runner: DhwRunner, simulation_inputs: DhwSimulationInputs
) -> DhwSimulationInputs:
    """Heat pump on demand with a light hot water demand; returns the inputs in use.

    The simulated heat pump heats up to its setpoint, where the one on board
    stops by itself at about 46 °C.
    """
    _update_parameters(
        control, heatpump_on_demand_enabled=True, heatpump_temperature_setpoint=46
    )
    inputs = simulation_inputs.model_copy(
        update={"dhw_hotwater_demand": FlowBoundary(flow=Stamped.stamp(2))}
    )
    runner.update_simulation_inputs(inputs)
    return inputs


def _run(
    runner: DhwRunner, ticks: int
) -> tuple[DhwSensorValues, DhwControlValues, DhwControllerState]:
    runner.run(ticks - 1)
    return runner.tick()


def _run_until_heatpump_boosts(control: DhwControl, runner: DhwRunner):
    return runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.is_boosting_heatpump
        ),
        within=timedelta(minutes=5),
    )


def _boosting_path_commanded_open(control_values: DhwControlValues) -> bool:
    return any(
        _tank_valves(control_values, tank)["boosting_supply"] == Valve.OPEN
        and _tank_valves(control_values, tank)["boosting_return"] == Valve.OPEN
        for tank in _TANKS
    )


def _run_until_heatpump_stopped(
    control: DhwControl, runner: DhwRunner
) -> list[DhwControlValues]:
    """Run until boosting is idle; returns the control values of every tick spent stopping.

    The simulated compressor stops as soon as the heat pump is switched off, so
    stopping takes a few ticks, in which the valves have not travelled yet.
    """
    while_stopping: list[DhwControlValues] = []

    def check(
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> None:
        if control.mode.is_stopping_heatpump:
            assert control_values.dhw_heatpump.on.value is False
            assert control_values.dhw_pump.on.value is True
            assert _boosting_path_commanded_open(control_values)
            while_stopping.append(control_values.model_copy(deep=True))

    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.is_boosting_idle
        ),
        within=timedelta(seconds=10),
        check=check,
    )
    assert while_stopping
    return while_stopping


def test_enabled_tanks_supply_the_taps_and_are_heated_together(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    _update_parameters(control, tank1_enabled=False)

    started, _, _ = _run_until_heatpump_boosts(control, runner)
    for _, control_values, controller_state in runner.ticks_for(timedelta(minutes=15)):
        assert _tank_valves(control_values, 1) == _CLOSED_TANK
        assert _tank_valves(control_values, 2) == _OPEN_TANK
        assert _tank_valves(control_values, 3) == _OPEN_TANK
        assert control_values.dhw_switch_heatpump.setpoint.value == Valve.OPEN
        assert control_values.dhw_switch_high_temperature.setpoint.value == Valve.CLOSED
        assert control_values.dhw_switch_low_temperature.setpoint.value == Valve.CLOSED
        assert control_values.dhw_heatpump.on.value is True
        assert _tank_states(controller_state) == [
            TankState.DISABLED.value,
            TankState.IN_USE.value,
            TankState.IN_USE.value,
        ]
    heated, _, _ = runner.tick()

    # High temperature boosting is enabled and has heat, and is still not used
    assert control.parameters.ht_boosting_enabled
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
    ]
    assert heated.dhw_temperature_tank1.temperature.value == pytest.approx(
        started.dhw_temperature_tank1.temperature.value, abs=0.5
    )
    for tank in ("dhw_temperature_tank2", "dhw_temperature_tank3"):
        assert (
            getattr(heated, tank).temperature.value
            > getattr(started, tank).temperature.value + 5
        )


def test_filling_waits_until_the_water_is_warm(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    sensor_values, control_values, _ = runner.tick()
    # The tanks start below the level from which they count as full, and cold
    assert max(_levels(sensor_values)) < control.parameters.full_level_lower_band
    assert (
        _water_leaving_the_tanks(sensor_values)
        < control.parameters.on_demand_fill_pause_temperature
    )

    sensor_values, control_values, _ = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            Valve.OPEN in _inlets_commanded(control_values)
        ),
        within=timedelta(minutes=30),
    )

    assert _water_leaving_the_tanks(sensor_values) == pytest.approx(
        control.parameters.on_demand_fill_resume_temperature, abs=0.1
    )
    assert _inlets_commanded(control_values) == [Valve.OPEN] * 3
    assert _filling_modes(runner) == ["idle", "filling"]


def test_filling_pauses_while_the_water_is_too_cold(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    runner.update_simulation_inputs(_without_recovered_heat(on_demand))
    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "filling"
        ),
        within=timedelta(minutes=40),
    )

    # A heat pump that no longer keeps up with the cold fresh water
    _update_parameters(control, heatpump_temperature_setpoint=40)
    paused, control_values, _ = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "idle"
        ),
        within=timedelta(minutes=20),
    )
    assert _water_leaving_the_tanks(paused) == pytest.approx(
        control.parameters.on_demand_fill_pause_temperature, abs=0.1
    )
    assert _inlets_commanded(control_values) == [Valve.CLOSED] * 3
    # The tanks stay in use while filling waits
    assert _tank_valves(control_values, 1)["outlet"] == Valve.OPEN

    _update_parameters(control, heatpump_temperature_setpoint=46)
    resumed, _, _ = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "filling"
        ),
        within=timedelta(minutes=20),
    )

    assert _water_leaving_the_tanks(resumed) == pytest.approx(
        control.parameters.on_demand_fill_resume_temperature, abs=0.1
    )
    assert _filling_modes(runner) == ["idle", "filling", "idle", "filling"]
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
    ]


def test_filling_stops_at_the_maximum_tank_level(
    control: DhwControl,
    runner: DhwRunner,
    on_demand: DhwSimulationInputs,
    alarms: DhwAlarms,
):
    _update_parameters(control, maximum_tank_level=200, full_level_lower_band=180)
    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "filling"
        ),
        within=timedelta(minutes=30),
    )

    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "idle"
        ),
        within=timedelta(minutes=40),
    )
    # The inlet valves take about 90 s to close
    sensor_values, _, _ = _run(runner, 120)

    assert _levels(sensor_values) == [pytest.approx(200, abs=3)] * 3
    assert sensor_values.dhw_freshwater_flow_supply.flow.value == pytest.approx(
        0, abs=0.1
    )
    assert _filling_modes(runner) == ["idle", "filling", "idle"]


def test_low_tanks_fill_with_cold_water(
    control: DhwControl,
    runner: DhwRunner,
    on_demand: DhwSimulationInputs,
    alarms: DhwAlarms,
):
    minimum_tank_level = 100
    # A heat pump too weak to warm the water up to where filling resumes
    _update_parameters(
        control,
        heatpump_temperature_setpoint=35,
        minimum_tank_level=minimum_tank_level,
    )
    runner.update_simulation_inputs(
        _without_recovered_heat(on_demand).model_copy(
            update={"dhw_hotwater_demand": FlowBoundary(flow=Stamped.stamp(10))}
        )
    )

    sensor_values, control_values, controller_state = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "filling"
        ),
        within=timedelta(minutes=15),
    )
    assert min(_levels(sensor_values)) == pytest.approx(minimum_tank_level, abs=1)
    assert (
        _water_leaving_the_tanks(sensor_values)
        < control.parameters.on_demand_fill_pause_temperature
    )
    assert _inlets_commanded(control_values) == [Valve.OPEN] * 3
    assert control_values.dhw_flowcontrol_dc.setpoint.value == Valve.OPEN
    assert (
        alarms.check_tanks_in_use_at_low_level(
            sensor_values, control_values, controller_state
        )
        is not None
    )

    sensor_values, control_values, controller_state = runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.filling_mode == "idle"
        ),
        within=timedelta(minutes=10),
    )

    assert min(_levels(sensor_values)) == pytest.approx(minimum_tank_level + 10, abs=1)
    assert (
        alarms.check_tanks_in_use_at_low_level(
            sensor_values, control_values, controller_state
        )
        is None
    )
    # The heat pump keeps heating the low tanks
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
    ]


def test_tank_joins_and_leaves_while_the_heat_pump_runs(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    _update_parameters(control, tank1_enabled=False)
    _run_until_heatpump_boosts(control, runner)

    _update_parameters(control, tank1_enabled=True, tank2_enabled=False)
    # The valves take about 90 s to travel
    sensor_values, control_values, controller_state = _run(runner, 120)

    assert _tank_valves(control_values, 1) == _OPEN_TANK
    assert _tank_valves(control_values, 2) == _CLOSED_TANK
    assert _tank_valves(control_values, 3) == _OPEN_TANK
    assert sensor_values.dhw_switch_tank1_outlet.position_rel.value == pytest.approx(
        1, abs=0.01
    )
    assert sensor_values.dhw_switch_tank2_outlet.position_rel.value == pytest.approx(
        0, abs=0.01
    )
    assert _tank_states(controller_state) == [
        TankState.IN_USE.value,
        TankState.DISABLED.value,
        TankState.IN_USE.value,
    ]
    assert (
        _flow_through_heatpump(sensor_values)
        >= control.parameters.heatpump_minimum_flow
    )
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
    ]


def test_heat_pump_keeps_its_flow_when_the_last_tank_is_disabled(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    _run_until_heatpump_boosts(control, runner)

    _update_parameters(
        control, tank1_enabled=False, tank2_enabled=False, tank3_enabled=False
    )
    for control_values in _run_until_heatpump_stopped(control, runner):
        assert _tank_valves(control_values, 1)["outlet"] == Valve.CLOSED

    _, control_values, _ = _run(runner, 5)

    assert [_tank_valves(control_values, tank) for tank in _TANKS] == [_CLOSED_TANK] * 3
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
        "stopping_heatpump",
        "idle",
    ]


def test_switching_to_on_demand_keeps_a_running_heat_pump_on(
    control: DhwControl, runner: DhwRunner
):
    _boost_with_heatpump(control, runner)

    _update_parameters(control, heatpump_on_demand_enabled=True)
    for _, control_values, _ in runner.ticks_for(timedelta(minutes=3)):
        assert control_values.dhw_heatpump.on.value is True
        assert [_tank_valves(control_values, tank)["outlet"] for tank in _TANKS] == [
            Valve.OPEN
        ] * 3

    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
    ]


def test_switching_to_on_demand_ends_high_temperature_boosting(
    control: DhwControl, runner: DhwRunner
):
    _update_parameters(
        control, minimum_tank_level=2, maximum_tank_level=10, full_level_lower_band=5
    )
    runner.run_until(
        lambda sensor_values, control_values, controller_state: (
            control.mode.is_boosting_high_temperature
        ),
        within=timedelta(minutes=5),
    )

    _update_parameters(control, heatpump_on_demand_enabled=True)
    _, control_values, _ = _run_until_heatpump_boosts(control, runner)

    assert control_values.dhw_switch_high_temperature.setpoint.value == Valve.CLOSED
    assert _boosting_modes(runner) == [
        "idle",
        "boosting_high_temperature",
        "starting_heatpump",
        "boosting_heatpump",
    ]


def test_switching_back_to_sequential_stops_the_heat_pump_with_flow(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    _update_parameters(
        control, heatpump_boosting_enabled=False, ht_boosting_enabled=False
    )
    _run_until_heatpump_boosts(control, runner)

    _update_parameters(control, heatpump_on_demand_enabled=False)
    _run_until_heatpump_stopped(control, runner)

    _, control_values, controller_state = _run(runner, 5)

    # Sequential control gives the tanks their roles again: one supplies the taps
    assert [_tank_valves(control_values, tank)["outlet"] for tank in _TANKS].count(
        Valve.OPEN
    ) == 1
    assert _tank_states(controller_state).count(TankState.IN_USE.value) == 1
    assert _boosting_modes(runner) == [
        "idle",
        "starting_heatpump",
        "boosting_heatpump",
        "stopping_heatpump",
        "idle",
    ]


def test_switching_back_to_sequential_keeps_flow_through_a_single_tank(
    control: DhwControl, runner: DhwRunner, on_demand: DhwSimulationInputs
):
    _update_parameters(
        control,
        tank2_enabled=False,
        tank3_enabled=False,
        heatpump_boosting_enabled=False,
        ht_boosting_enabled=False,
    )
    _run_until_heatpump_boosts(control, runner)

    _update_parameters(control, heatpump_on_demand_enabled=False)
    for control_values in _run_until_heatpump_stopped(control, runner):
        assert _tank_valves(control_values, 1)["boosting_supply"] == Valve.OPEN
        assert _tank_valves(control_values, 1)["boosting_return"] == Valve.OPEN

    _, control_values, controller_state = _run(runner, 5)

    assert _tank_valves(control_values, 1) == _OPEN_TANK | {
        "boosting_supply": 0.0,
        "boosting_return": 0.0,
    }
    assert _tank_states(controller_state)[0] == TankState.IN_USE.value


def test_switching_back_to_sequential_fills_a_tank_again(
    control: DhwControl, runner: DhwRunner
):
    def tank_fills(
        sensor_values: DhwSensorValues,
        control_values: DhwControlValues,
        controller_state: DhwControllerState,
    ) -> bool:
        return sensor_values.dhw_freshwater_flow_supply.flow.value > 1

    runner.run_until(tank_fills, within=timedelta(minutes=3))

    # The water is still cold, so heat pump on demand does not fill
    _update_parameters(control, heatpump_on_demand_enabled=True)
    sensor_values, _, _ = _run(runner, 180)
    assert sensor_values.dhw_freshwater_flow_supply.flow.value == pytest.approx(
        0, abs=0.1
    )

    _update_parameters(control, heatpump_on_demand_enabled=False)
    _, _, controller_state = runner.run_until(tank_fills, within=timedelta(minutes=3))

    assert _tank_states(controller_state).count(TankState.FILLING.value) == 1


def test_filling_waits_for_water_to_circulate_past_the_temperature_sensor(
    parameters: DhwParameters, sensor_values: DhwSensorValues
):
    control = DhwControl(
        parameters.model_copy(update={"heatpump_on_demand_enabled": True}),
        lambda: datetime(2026, 1, 1, tzinfo=UTC),
    )
    for level in (
        sensor_values.dhw_level_tank1,
        sensor_values.dhw_level_tank2,
        sensor_values.dhw_level_tank3,
    ):
        level.level.value = 100
    sensor_values.dhw_temperature_boosting_supply.temperature.value = 50

    sensor_values.dhw_flow_boosting.flow.value = 0
    standing_water, _ = control.control(sensor_values)
    assert _inlets_commanded(standing_water) == [Valve.CLOSED] * 3

    sensor_values.dhw_flow_boosting.flow.value = 25
    circulating_water, _ = control.control(sensor_values)
    assert _inlets_commanded(circulating_water) == [Valve.OPEN] * 3


@pytest.mark.parametrize(
    ("update", "message"),
    [
        (
            {"on_demand_fill_pause_temperature": 41},
            "pause temperature must not be below minimum tank temperature",
        ),
        (
            {"on_demand_fill_resume_temperature": 43},
            "pause temperature must be below on demand fill resume temperature",
        ),
        (
            {"on_demand_fill_resume_temperature": 61},
            "resume temperature must not be above maximum tank temperature",
        ),
    ],
)
def test_fill_temperatures_stay_between_the_tank_limits(
    parameters: DhwParameters, update: dict[str, float], message: str
):
    on_demand = parameters.model_dump() | update | {"heatpump_on_demand_enabled": True}

    with pytest.raises(ValueError, match=message):
        DhwParameters.model_validate(on_demand)


def test_fill_temperatures_are_only_checked_with_heat_pump_on_demand(
    parameters: DhwParameters,
):
    sequential = parameters.model_dump() | {
        "minimum_tank_temperature": 44,
        "ht_boosting_start": 55,
        "heatpump_boosting_start": 44,
    }

    assert not DhwParameters.model_validate(sequential).heatpump_on_demand_enabled
