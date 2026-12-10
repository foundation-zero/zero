from datetime import timedelta
from unittest.mock import MagicMock

import pytest

from loads.api.messaging import Messaging
from loads.registry import ALARMS, SENSOR_VARIABLES, sail_system_sensors
from loads.sensors.sail_system import MainHalyard

MAX_MESSAGE_AGE = timedelta(seconds=30)
LOAD_VARIABLE_ID = "main-halyard-load"


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock()


@pytest.fixture
def messaging(clock: FakeClock) -> Messaging:
    return Messaging(
        mqtt_client=MagicMock(),
        modules=[sail_system_sensors],
        variable_definitions=SENSOR_VARIABLES,
        alarm_definitions=ALARMS,
        max_message_age=MAX_MESSAGE_AGE,
        clock=clock,
    )


async def receive_load(messaging: Messaging, decakilograms: int):
    await messaging._receivers[MainHalyard.TOPIC].handle(
        MainHalyard.model_validate(
            {
                "st_Load/i_Load": decakilograms,
                "st_Load/x_Failure": False,
                "st_Load/x_MaxLimitReached": False,
                "st_Load/i_MaxLoadSetting": 2000,
            }
        )
    )


def test_value_is_none_before_any_message(messaging: Messaging):
    assert messaging.get_variable_value(LOAD_VARIABLE_ID) is None


async def test_value_is_returned_within_max_age(messaging: Messaging, clock: FakeClock):
    await receive_load(messaging, 1200)
    clock.now = MAX_MESSAGE_AGE.total_seconds()

    assert messaging.get_variable_value(LOAD_VARIABLE_ID) == pytest.approx(12.0)


async def test_value_is_none_after_max_age(messaging: Messaging, clock: FakeClock):
    await receive_load(messaging, 1200)
    clock.now = MAX_MESSAGE_AGE.total_seconds() + 0.1

    assert messaging.get_variable_value(LOAD_VARIABLE_ID) is None


async def test_lookup_survives_expiry_between_reads():
    times = iter([0.0, MAX_MESSAGE_AGE.total_seconds(), 100.0])
    messaging = Messaging(
        mqtt_client=MagicMock(),
        modules=[sail_system_sensors],
        variable_definitions=SENSOR_VARIABLES,
        alarm_definitions=ALARMS,
        max_message_age=MAX_MESSAGE_AGE,
        clock=lambda: next(times, 100.0),
    )
    await receive_load(messaging, 1200)

    assert messaging.get_variable_value(LOAD_VARIABLE_ID) == pytest.approx(12.0)
    assert messaging.get_variable_value(LOAD_VARIABLE_ID) is None


async def test_new_message_restores_value(messaging: Messaging, clock: FakeClock):
    await receive_load(messaging, 1200)
    clock.now = 100.0
    await receive_load(messaging, 1400)

    assert messaging.get_variable_value(LOAD_VARIABLE_ID) == pytest.approx(14.0)
