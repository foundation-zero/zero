from datetime import UTC, datetime, timedelta
from functools import partial
from types import SimpleNamespace
from typing import Any
from unittest import mock
from unittest.mock import AsyncMock, Mock, call

import pytest

from tests.helpers.collector import PolarsCollector
from tests.helpers.simulation_runner import (
    SimulationTestRunner,
    flatten_controller_state,
)
from tests.orchestration.simples import (
    SimpleParameters,
    simple_control_values,
    simple_controller_state,
)
from thrs.control.modules.thrusters.control import (
    ThrustersAlarms,
    ThrustersControl,
    ThrustersParameters,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
    ThrustersSimulationOutputs,
)
from thrs.control.state import AutomationMode
from thrs.input_output.alarms import Alarm
from thrs.input_output.base import CombinedValues, Stamped
from thrs.input_output.definitions.system import AmcsMode, AmcsModeStatus
from thrs.input_output.fmu_mapping import build_fmu_key_mapping
from thrs.orchestration.module import Module
from thrs.orchestration.simulation import Simulation, SimulationUnit
from thrs.persistence.engine import NoopPersistentEngine
from thrs.persistence.manager import PersistManager
from thrs.runtime.descriptions.simulation import THRUSTERS_SIMULATION_INPUTS
from thrs.runtime.runners.control import ControlRunner
from thrs.runtime.runners.lockstep import LockstepRunner
from thrs.runtime.runners.simulator import SimulationRunner
from thrs.simulation.fmu import Fmu
from thrs.simulation.io_mapping import ThrsModelIoMapping, flatten_model_values


def _mock_description(control: Mock, alarms: Mock) -> Mock:
    """Stand-in ModuleDescription whose factories return the given mock control and alarms.

    Switching to automatic builds the control from this factory, so the tests get the
    mock and need no real control class.
    """
    description = Mock()
    description.control.return_value = control
    description.alarms.return_value = alarms
    return description


def test_simulation_test_runner(thrusters_fmu: Fmu):
    simulation_inputs = THRUSTERS_SIMULATION_INPUTS

    simulation = Simulation(
        ThrustersSensorValues,
        ThrustersSimulationOutputs,
        thrusters_fmu,
        simulation_inputs,
        datetime.now(UTC),
        timedelta(seconds=1),
    )

    control = ThrustersControl(ThrustersParameters(), simulation.time)
    alarms = ThrustersAlarms(simulation.time)

    io_mapping = ThrsModelIoMapping(ThrustersSensorValues, ThrustersSimulationOutputs)
    collector = PolarsCollector()
    runner = SimulationTestRunner(simulation, simulation_inputs, control, alarms)
    _, _, controller_state = runner.run(20, collector)
    frame = collector.result()
    inputs = io_mapping.generate_inputs(
        ThrustersControlValues.initial(), simulation_inputs
    )
    outputs = thrusters_fmu.tick(
        inputs,
        timedelta(seconds=1),
    )
    mock_fmu_outputs = io_mapping.construct_outputs(
        inputs,
        outputs,
        ThrustersControlValues.initial(),
        simulation_inputs,
        datetime.now(UTC),
    )[2]

    assert frame is not None
    assert frame["time"][-1] - frame["time"][0] == timedelta(seconds=19)

    all_keys = partial(build_fmu_key_mapping, fmu_only=False)
    not_in_fmu = {
        *flatten_model_values(ThrustersSensorValues.initial(), all_keys),
        *flatten_model_values(ThrustersControlValues.initial(), all_keys),
        *flatten_controller_state(controller_state),
        *flatten_model_values(simulation_inputs, all_keys),
    } - {
        *flatten_model_values(ThrustersSensorValues.initial(), build_fmu_key_mapping),
        *flatten_model_values(ThrustersControlValues.initial(), build_fmu_key_mapping),
        *flatten_model_values(simulation_inputs, build_fmu_key_mapping),
    }

    assert (
        set(frame.columns)
        == set(mock_fmu_outputs.keys()) | {"time", "control_mode"} | not_in_fmu
    )


def _lockstep_runner() -> tuple[LockstepRunner[Any, Any, Any], SimpleNamespace]:
    """A lockstep runner on mock channels, with what its simulation and control return."""
    control_values = simple_control_values(flow=1.0)
    controller_state = simple_controller_state()
    parameters = SimpleParameters()
    sensor_values = Mock(mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)))

    combined_sensor_values = CombinedValues(values={"module": sensor_values})
    combined_control_values = CombinedValues(values={"module": control_values})

    control = Mock()
    control.initial.return_value = (control_values, controller_state)
    control.control.return_value = (control_values, controller_state)
    control.parameters = parameters

    simulation = Mock()
    simulation.tick.return_value = SimpleNamespace(
        sensor_values=combined_sensor_values,
        control_values=combined_control_values,
        simulation_inputs=mock.sentinel.simulation_inputs,
        simulation_outputs=mock.sentinel.simulation_outputs,
    )

    control_channels = Mock()
    control_channels.get_parameters.return_value = parameters
    control_channels.get_automation_modes.return_value = None
    control_channels.get_manual_controls.return_value = control_values
    control_channels.get_control_values_set.return_value = None
    control_channels.get_actuated_control_values.return_value = None
    control_channels.send_control_values = AsyncMock()
    control_channels.send_computed_values = AsyncMock()
    control_channels.send_controller_state = AsyncMock()
    control_channels.send_actuated_control_values = AsyncMock()

    simulation_channels = Mock()
    simulation_channels.get_simulation_inputs.return_value = None
    simulation_channels.send_device_values = AsyncMock()
    simulation_channels.send_simulation_inputs = AsyncMock()
    simulation_channels.send_simulation_outputs = AsyncMock()

    alarms = Mock()
    alarms.check.return_value = list[Alarm]()

    module = Module(
        "module",
        description=_mock_description(control, alarms),
        channels=control_channels,
        time_fn=datetime.now,
    )
    module.set_automation_mode(AutomationMode(mode="automatic"))

    runner = LockstepRunner(
        [module],
        SimulationUnit(simulation, simulation_channels),
        PersistManager(NoopPersistentEngine()),
    )
    return runner, SimpleNamespace(
        control=control,
        simulation=simulation,
        alarms=alarms,
        control_channels=control_channels,
        simulation_channels=simulation_channels,
        sensor_values=sensor_values,
        control_values=control_values,
        controller_state=controller_state,
        parameters=parameters,
        combined_sensor_values=combined_sensor_values,
        combined_control_values=combined_control_values,
    )


def _sends(mocks: SimpleNamespace) -> list[AsyncMock]:
    return [
        mocks.control_channels.send_control_values,
        mocks.control_channels.send_computed_values,
        mocks.control_channels.send_controller_state,
        mocks.control_channels.send_actuated_control_values,
        mocks.simulation_channels.send_device_values,
        mocks.simulation_channels.send_simulation_inputs,
        mocks.simulation_channels.send_simulation_outputs,
    ]


async def test_lockstep_runner_ticks_in_memory():
    runner, mocks = _lockstep_runner()

    for _ in range(3):
        await runner.tick()

    assert [send.await_count for send in _sends(mocks)] == [0] * 7

    simulated = [
        control_values.values["module"].go_with_the
        for [control_values], _ in mocks.simulation.tick.call_args_list
    ]
    assert simulated == [mocks.control_values.go_with_the] * 3
    assert mocks.control.control.call_args_list == [call(mocks.sensor_values)] * 3
    assert (
        mocks.control.update_parameters.call_args_list == [call(mocks.parameters)] * 3
    )
    assert (
        mocks.alarms.check.call_args_list
        == [call(mocks.sensor_values, mocks.control_values, mocks.controller_state)] * 3
    )
    assert mocks.controller_state.automation_mode == AutomationMode(mode="automatic")
    assert mocks.controller_state.manual_values == mocks.control_values


async def test_lockstep_runner_gives_control_the_values_the_simulation_actuated():
    runner, mocks = _lockstep_runner()
    actuated = simple_control_values(flow=7.0)
    combined_actuated = CombinedValues(values={"module": actuated})
    mocks.simulation.tick.return_value.control_values = combined_actuated
    [module] = runner.control_modules

    await runner.tick()
    # Leaving automatic, manual starts from the actuated control values.
    module.set_automation_mode(AutomationMode(mode="manual"))
    await runner.tick()
    await runner.tick()

    assert mocks.simulation.tick.call_args == call(combined_actuated)
    assert not mocks.control_channels.get_actuated_control_values.called


async def test_lockstep_runner_simulates_on_the_control_values_of_the_previous_tick():
    runner, mocks = _lockstep_runner()
    flows = iter([1.0, 2.0])

    def control_in_place(*_: object) -> tuple[Any, Any]:
        mocks.control_values.go_with_the.flow = Stamped.stamp(next(flows))
        return mocks.control_values, mocks.controller_state

    mocks.control.control.side_effect = control_in_place

    await runner.tick()
    await runner.tick()

    [simulated], _ = mocks.simulation.tick.call_args
    assert simulated.values["module"].go_with_the.flow.value == 1.0


async def test_lockstep_runner_publishes_the_latest_tick_once():
    runner, mocks = _lockstep_runner()

    for _ in range(3):
        await runner.tick()
    await runner.publish()
    await runner.publish()

    channels = mocks.control_channels
    channels.send_control_values.assert_awaited_once_with(mocks.control_values)
    channels.send_computed_values.assert_awaited_once_with(mocks.sensor_values)
    channels.send_controller_state.assert_awaited_once_with(mocks.controller_state)
    channels.send_actuated_control_values.assert_awaited_once_with(mocks.control_values)
    simulation_channels = mocks.simulation_channels
    simulation_channels.send_device_values.assert_awaited_once_with(
        mocks.combined_sensor_values, mocks.combined_control_values
    )
    simulation_channels.send_simulation_inputs.assert_awaited_once_with(
        mock.sentinel.simulation_inputs
    )
    simulation_channels.send_simulation_outputs.assert_awaited_once_with(
        mock.sentinel.simulation_outputs
    )


async def test_lockstep_runner_publishes_nothing_before_the_first_tick():
    runner, mocks = _lockstep_runner()

    await runner.publish()

    assert [send.await_count for send in _sends(mocks)] == [0] * 7


async def test_lockstep_runner_publishes_a_tick_again_after_a_failed_publish():
    runner, mocks = _lockstep_runner()
    send_outputs = mocks.simulation_channels.send_simulation_outputs
    send_outputs.side_effect = [RuntimeError("broker gone"), None]

    await runner.tick()
    with pytest.raises(ExceptionGroup):
        await runner.publish()
    await runner.publish()

    assert send_outputs.await_count == 2


async def test_control_runner_ticks_and_uses_channels():
    control_values = simple_control_values(flow=1.0)
    control_values_new = simple_control_values(flow=2.0)
    controller_state = simple_controller_state()
    parameters = mock.sentinel.parameters
    sensor_values = Mock(mode=AmcsModeStatus(mode=Stamped.stamp(AmcsMode.EXTERNAL)))

    mock_liveness = Mock()

    control = Mock()
    control.initial.return_value = (control_values, controller_state)
    control.control.return_value = (control_values, controller_state)
    control.parameters = parameters
    control.mode = None
    control.manual_controls = control_values

    channels = Mock()
    channels.get_parameters.return_value = parameters
    channels.get_automation_modes.return_value = None
    channels.get_manual_controls.return_value = control_values_new
    channels.get_control_values_set.return_value = None
    channels.get_actuated_control_values.return_value = control_values
    channels.get_sensor_values.return_value = sensor_values
    channels.send_computed_values = AsyncMock()
    channels.send_control_values = AsyncMock()
    channels.send_controller_state = AsyncMock()
    channels.send_actuated_control_values = AsyncMock()

    alarms = Mock()
    alarms.check.return_value = list[Alarm]()

    module = Module(
        "module",
        description=_mock_description(control, alarms),
        channels=channels,
        time_fn=datetime.now,
    )
    module.set_automation_mode(AutomationMode(mode="automatic"))

    persistence = PersistManager(NoopPersistentEngine())
    runner = ControlRunner([module], mock_liveness, persistence)

    for _ in range(2):
        await runner.tick()

    assert mock_liveness.signal.call_count == 2

    assert channels.get_sensor_values.call_count == 2
    assert channels.send_computed_values.await_count == 2
    assert control.control.call_count == 2
    assert alarms.check.call_count == 2

    assert control.update_parameters.call_count == 2

    assert channels.send_control_values.await_count == 2
    assert channels.send_controller_state.await_count == 2
    assert controller_state.automation_mode == AutomationMode(mode="automatic")
    assert channels.send_actuated_control_values.await_count == 2
    # Manual holds the UI value; automatic output is no longer tracked into it
    assert controller_state.manual_values == control_values_new

    channels.send_computed_values.assert_has_awaits(
        [call(sensor_values), call(sensor_values)]
    )
    channels.send_control_values.assert_has_awaits(
        [call(control_values), call(control_values)]
    )
    channels.send_controller_state.assert_has_awaits(
        [call(controller_state), call(controller_state)]
    )


async def test_simulation_runner_ticks_and_uses_inputs():
    control_values: dict[str, Any] = {}
    simulation_inputs = SimpleNamespace()
    sensor_values: dict[str, Any] = {}
    simulation_outputs = SimpleNamespace()

    mock_liveness = Mock()

    simulation = Mock()
    simulation.tick.return_value = SimpleNamespace(
        sensor_values=sensor_values,
        control_values=control_values,
        simulation_inputs=simulation_inputs,
        simulation_outputs=simulation_outputs,
    )

    channels = Mock()
    channels.get_control_values.return_value = control_values
    channels.get_simulation_inputs.return_value = simulation_inputs
    channels.send_device_values = AsyncMock()
    channels.send_simulation_inputs = AsyncMock()
    channels.send_simulation_outputs = AsyncMock()

    simulation_module = SimulationUnit(simulation, channels)

    runner = SimulationRunner(simulation_module, mock_liveness)

    for _ in range(4):
        await runner.tick()

    assert mock_liveness.signal.call_count == 4

    assert channels.get_control_values.call_count == 4
    assert simulation.update_simulation_inputs.call_count == 4
    assert simulation.tick.call_count == 4

    assert channels.send_device_values.await_count == 4
    assert channels.send_simulation_inputs.await_count == 4
    assert channels.send_simulation_outputs.await_count == 4

    simulation.tick.assert_has_calls(
        [
            call(control_values),
            call(control_values),
            call(control_values),
            call(control_values),
        ]
    )
    assert (
        channels.send_device_values.await_args_list
        == [call(sensor_values, control_values)] * 4
    )
    channels.send_simulation_inputs.assert_has_awaits(
        [
            call(simulation_inputs),
            call(simulation_inputs),
            call(simulation_inputs),
            call(simulation_inputs),
        ]
    )
    channels.send_simulation_outputs.assert_has_awaits(
        [
            call(simulation_outputs),
            call(simulation_outputs),
            call(simulation_outputs),
            call(simulation_outputs),
        ]
    )
