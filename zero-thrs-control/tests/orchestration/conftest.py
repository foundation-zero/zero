from datetime import datetime
from unittest import mock

import pytest

from tests.helpers.modules import make_async_channels
from tests.orchestration.simples import (
    SimpleInOut,
    SimpleModule,
    SimpleModuleFactory,
    SimpleParameters,
    simple_non_advisory_values,
)
from thrs.classes.control import Control
from thrs.input_output.alarms import Alarm, BaseAlarms
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.orchestration.module import Module


@pytest.fixture
def mock_control() -> mock.Mock:
    control = mock.Mock(Control)
    control.parameters = SimpleParameters()
    control.mode = None
    return control


@pytest.fixture
def mock_alarms() -> mock.Mock:
    alarms = mock.Mock(BaseAlarms)
    alarms.check.return_value = list[Alarm]()
    return alarms


@pytest.fixture
def mock_channels() -> mock.Mock:
    return make_async_channels()


@pytest.fixture
def mock_description(mock_control: mock.Mock, mock_alarms: mock.Mock) -> mock.Mock:
    description = mock.Mock()
    description.parameters_cls = SimpleParameters
    description.control.return_value = mock_control
    description.alarms.return_value = mock_alarms
    return description


@pytest.fixture
def module_factory(
    mock_channels: mock.Mock, mock_description: mock.Mock
) -> SimpleModuleFactory:
    def make_module(name: str = "test") -> SimpleModule:
        return Module(
            name,
            description=mock_description,
            channels=mock_channels,
            time_fn=datetime.now,
        )

    return make_module


@pytest.fixture
def advisory_sensor_values() -> mock.Mock:
    return mock.Mock(mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)))


@pytest.fixture
def manual_values() -> SimpleInOut:
    return simple_non_advisory_values(flow=2.0)


@pytest.fixture
def local_sensor_values() -> mock.Mock:
    return mock.Mock(mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.LOCAL)))
