from datetime import UTC, datetime, timedelta

import pytest

from thrs.control.modules.dhw.control import (
    DhwAlarms,
    DhwControllerState,
    DhwParameters,
)
from thrs.control.modules.dhw.io import DhwControlValues, DhwSensorValues
from thrs.input_output.base import Stamped
from thrs.input_output.definitions import sensor
from thrs.input_output.definitions.units import TankState

WARNING_CODE = "Tank in use below minimum temperature"
STALE_CODE = "Heatpump reading stale"
NO_FLOW_CODE = "Heatpump running without flow"
NOT_STOPPING_CODE = "Heatpump compressor not stopping"
STARTED = datetime(2026, 1, 1, tzinfo=UTC)


class _Clock:
    def __init__(self) -> None:
        self.now = STARTED

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture
def clock() -> _Clock:
    return _Clock()


@pytest.fixture
def alarms(clock: _Clock) -> DhwAlarms:
    """Alarms checked on their own need no simulation, only a clock."""
    return DhwAlarms(clock)


def controller_state(
    tank1_state: TankState, parameters: DhwParameters
) -> DhwControllerState:
    state = DhwControllerState.initial()
    state.parameters = parameters
    state.dhw_tanks_controller.tank1_state.value = tank1_state
    state.dhw_tanks_controller.tank2_state.value = TankState.STANDBY
    state.dhw_tanks_controller.tank3_state.value = TankState.STANDBY
    return state


def test_cold_tank_in_use_raises_warning(
    alarms: DhwAlarms,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    sensor_values.dhw_temperature_tank1.temperature.value = (
        parameters.minimum_tank_temperature - 5
    )

    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.IN_USE, parameters),
    )

    warning = next(alarm for alarm in raised if alarm.code == WARNING_CODE)
    assert "no other tank is available" in warning.message


def test_hot_tank_in_use_raises_no_warning(
    alarms: DhwAlarms,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    sensor_values.dhw_temperature_tank1.temperature.value = (
        parameters.minimum_tank_temperature + 5
    )

    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.IN_USE, parameters),
    )

    assert not [alarm for alarm in raised if alarm.code == WARNING_CODE]


def test_cold_tank_not_in_use_raises_no_warning(
    alarms: DhwAlarms,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    sensor_values.dhw_temperature_tank1.temperature.value = (
        parameters.minimum_tank_temperature - 5
    )

    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.NEEDS_BOOST, parameters),
    )

    assert not [alarm for alarm in raised if alarm.code == WARNING_CODE]


def _stale_alarms(
    alarms: DhwAlarms, sensor_values: DhwSensorValues, parameters: DhwParameters
) -> list[str]:
    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.STANDBY, parameters),
    )
    return [alarm.message for alarm in raised if alarm.code == STALE_CODE]


def _read_heatpump(sensor_values: DhwSensorValues) -> None:
    sensor_values.dhw_heatpump = sensor.Heatpump(
        on=Stamped(value=False, timestamp=STARTED),
        compressor_speed=Stamped(value=0, timestamp=STARTED),
    )


@pytest.mark.parametrize(
    ("age", "messages"),
    [(30, []), (31, ["Heatpump last read 31 s ago"])],
)
def test_heatpump_reading_older_than_30_s_raises_warning(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    age: int,
    messages: list[str],
):
    _read_heatpump(sensor_values)
    clock.now = STARTED + timedelta(seconds=age)

    assert _stale_alarms(alarms, sensor_values, parameters) == messages


def test_heatpump_reading_age_follows_the_compressor_speed(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    # In the simulation the heat pump's on comes from the control values, stamped
    # every tick, and its compressor speed from the simulation input
    clock.now = STARTED + timedelta(seconds=31)
    sensor_values.dhw_heatpump = sensor.Heatpump(
        on=Stamped(value=False, timestamp=clock.now),
        compressor_speed=Stamped(value=0, timestamp=STARTED),
    )

    assert _stale_alarms(alarms, sensor_values, parameters) == [
        "Heatpump last read 31 s ago"
    ]


@pytest.mark.parametrize(
    ("running", "messages"),
    [(30, []), (31, ["Heatpump not read since DHW started 31 s ago"])],
)
def test_heatpump_not_read_raises_warning_once_dhw_ran_30_s(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    running: int,
    messages: list[str],
):
    sensor_values.dhw_heatpump = None
    # DHW gets its first Sensor values well after its alarms were built
    clock.now = STARTED + timedelta(seconds=100)
    assert _stale_alarms(alarms, sensor_values, parameters) == []

    clock.now += timedelta(seconds=running)

    assert _stale_alarms(alarms, sensor_values, parameters) == messages


@pytest.mark.parametrize("read", [True, False])
def test_heatpump_reading_stale_raises_no_warning_with_heatpump_boosting_disabled(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    read: bool,
):
    if read:
        _read_heatpump(sensor_values)
    else:
        sensor_values.dhw_heatpump = None
    disabled = parameters.model_copy(update={"heatpump_boosting_enabled": False})
    _stale_alarms(alarms, sensor_values, disabled)
    clock.now = STARTED + timedelta(minutes=5)

    assert _stale_alarms(alarms, sensor_values, disabled) == []


def _no_flow_alarms(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    compressor_speed: float,
) -> list[str]:
    sensor_values.dhw_heatpump = sensor.Heatpump(
        on=Stamped(value=False, timestamp=clock.now),
        compressor_speed=Stamped(value=compressor_speed, timestamp=clock.now),
    )
    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.STANDBY, parameters),
    )
    return [alarm.message for alarm in raised if alarm.code == NO_FLOW_CODE]


def test_compressor_running_without_flow_raises_alarm_after_2_minutes(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    # The heat pump's valve reads closed: no water flows through it
    assert _no_flow_alarms(alarms, clock, sensor_values, parameters, 0.5) == []
    clock.now += timedelta(seconds=119)
    assert _no_flow_alarms(alarms, clock, sensor_values, parameters, 0.5) == []
    clock.now += timedelta(seconds=1)

    assert _no_flow_alarms(alarms, clock, sensor_values, parameters, 0.5) == [
        "Heatpump compressor at 50% with 0.0 L/min through the heatpump for 120 s"
    ]


@pytest.mark.parametrize(("compressor_speed", "flow"), [(0, 0), (0.5, 20)])
def test_compressor_stopped_or_with_flow_raises_no_alarm(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    compressor_speed: float,
    flow: float,
):
    sensor_values.dhw_switch_heatpump.position_rel.value = 1.0
    sensor_values.dhw_flow_boosting.flow.value = flow

    for _ in range(5):
        assert (
            _no_flow_alarms(alarms, clock, sensor_values, parameters, compressor_speed)
            == []
        )
        clock.now += timedelta(minutes=1)


def _not_stopping_alarms(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    switched_on: bool,
    compressor_speed: float,
) -> list[str]:
    sensor_values.dhw_heatpump = sensor.Heatpump(
        on=Stamped(value=switched_on, timestamp=clock.now),
        compressor_speed=Stamped(value=compressor_speed, timestamp=clock.now),
    )
    control_values = DhwControlValues.initial()
    control_values.dhw_heatpump.on = Stamped(value=switched_on, timestamp=clock.now)
    raised = alarms.check(
        sensor_values,
        control_values,
        controller_state(TankState.STANDBY, parameters),
    )
    return [alarm.message for alarm in raised if alarm.code == NOT_STOPPING_CODE]


def test_compressor_running_after_switch_off_raises_warning_after_stopping_timeout(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    timeout = timedelta(seconds=parameters.heatpump_stopping_timeout)
    assert (
        _not_stopping_alarms(alarms, clock, sensor_values, parameters, False, 0.5) == []
    )
    clock.now += timeout - timedelta(seconds=1)
    assert (
        _not_stopping_alarms(alarms, clock, sensor_values, parameters, False, 0.5) == []
    )
    clock.now += timedelta(seconds=1)

    assert _not_stopping_alarms(
        alarms, clock, sensor_values, parameters, False, 0.5
    ) == ["Heatpump switched off, but its compressor still at 50% after 600 s"]


@pytest.mark.parametrize(("switched_on", "compressor_speed"), [(True, 0.5), (False, 0)])
def test_compressor_switched_on_or_stopped_raises_no_not_stopping_warning(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    switched_on: bool,
    compressor_speed: float,
):
    for _ in range(15):
        assert (
            _not_stopping_alarms(
                alarms, clock, sensor_values, parameters, switched_on, compressor_speed
            )
            == []
        )
        clock.now += timedelta(minutes=1)


def test_heatpump_reading_stale_raises_warning_with_heat_pump_on_demand(
    alarms: DhwAlarms,
    clock: _Clock,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    _read_heatpump(sensor_values)
    on_demand = parameters.model_copy(
        update={"heatpump_boosting_enabled": False, "heatpump_on_demand_enabled": True}
    )
    clock.now = STARTED + timedelta(seconds=31)

    assert _stale_alarms(alarms, sensor_values, on_demand) == [
        "Heatpump last read 31 s ago"
    ]


def test_cold_tank_in_use_with_heat_pump_on_demand_names_no_other_tank(
    alarms: DhwAlarms,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
):
    sensor_values.dhw_temperature_tank1.temperature.value = 37
    on_demand = parameters.model_copy(update={"heatpump_on_demand_enabled": True})

    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(TankState.IN_USE, on_demand),
    )

    warning = next(alarm for alarm in raised if alarm.code == WARNING_CODE)
    assert warning.message == "Tank 1 in use at 37.0°C, below minimum 42.0°C"


@pytest.mark.parametrize(
    ("heatpump_on_demand_enabled", "tank1_state", "messages"),
    [
        (True, TankState.IN_USE, ["Tank 1 in use at 20 L, below minimum 30.0 L"]),
        (True, TankState.DISABLED, []),
        # A tank in use drains to its minimum level in sequential operation
        (False, TankState.IN_USE, []),
    ],
)
def test_low_tank_in_use_raises_warning_with_heat_pump_on_demand(
    alarms: DhwAlarms,
    sensor_values: DhwSensorValues,
    parameters: DhwParameters,
    heatpump_on_demand_enabled: bool,
    tank1_state: TankState,
    messages: list[str],
):
    sensor_values.dhw_level_tank1.level.value = 20
    sensor_values.dhw_level_tank2.level.value = 200
    sensor_values.dhw_level_tank3.level.value = 200

    raised = alarms.check(
        sensor_values,
        DhwControlValues.initial(),
        controller_state(
            tank1_state,
            parameters.model_copy(
                update={"heatpump_on_demand_enabled": heatpump_on_demand_enabled}
            ),
        ),
    )

    assert [
        alarm.message for alarm in raised if alarm.code == "Tanks in use at low level"
    ] == messages
