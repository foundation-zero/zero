from datetime import UTC, datetime
from unittest import mock

from structlog.testing import capture_logs

from tests.helpers.modules import (
    ConfigurableParameters,
    make_async_channels,
    make_module,
)
from tests.orchestration.simples import (
    SimpleInOut,
    SimpleModuleFactory,
    simple_advisory_values,
    simple_control_values,
    simple_controller_state,
    simple_non_advisory_values,
)
from thrs.control.state import AutomationMode
from thrs.orchestration.module import Module


async def test_module_returns_control_when_sensor_values_are_none(
    mock_control: mock.Mock, mock_alarms: mock.Mock, module_factory: SimpleModuleFactory
):
    initial = simple_control_values(flow=1.0)
    mock_control.initial.return_value = (initial, simple_controller_state())

    module = module_factory()

    control_values, _ = await module.tick(None)

    assert control_values == initial
    assert mock_control.control.call_count == 0
    assert mock_alarms.check.call_count == 0


async def test_module_returns_initial_control_when_manual(
    advisory_sensor_values: mock.Mock,
    mock_control: mock.Mock,
    mock_alarms: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    initial = simple_control_values(flow=1.0)
    mock_control.initial.return_value = (initial, simple_controller_state())

    module = module_factory()

    control_values, _ = await module.tick(advisory_sensor_values)

    assert control_values == initial
    assert mock_control.control.call_count == 0
    assert mock_alarms.check.call_args_list == [
        mock.call(advisory_sensor_values, initial, mock.ANY)
    ]


async def test_module_returns_control_when_automatic(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    mock_alarms: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_control.control.return_value = (
        mock.sentinel.control_values,
        simple_controller_state(),
    )

    mock_channels.get_manual_controls.return_value = None

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))

    control_values, _ = await module.tick(advisory_sensor_values)

    assert control_values == mock.sentinel.control_values
    assert mock_control.control.call_args_list == [mock.call(advisory_sensor_values)]
    assert mock_alarms.check.call_args_list == [
        mock.call(advisory_sensor_values, mock.sentinel.control_values, mock.ANY)
    ]


async def test_module_forces_manual_and_seeds_actuated_when_not_advisory(
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """Non-advisory means the AMCS is in control.

    The module must force manual mode and seed the manual controls with the
    actuated control values so a later takeover is bumpless.
    """
    actuated = simple_control_values(flow=6.0)

    mock_control.initial.return_value = (
        mock.sentinel.initial_control_values,
        simple_controller_state(),
    )

    mock_channels.get_actuated_control_values.return_value = actuated

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))

    await module.tick(manual_values)

    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.automation_mode == AutomationMode(mode="manual")
    assert controller_state.control_mode is None
    assert controller_state.manual_values == actuated


async def test_module_forces_manual_even_without_actuated_values(
    local_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """Without actuated feedback we can still not stay automatic when the AMCS is in control.

    Manual controls keep their last value.
    """
    initial_control_values = simple_control_values(flow=1.0)
    mock_control.initial.return_value = (
        initial_control_values,
        simple_controller_state(),
    )
    mock_control.control.return_value = (
        initial_control_values,
        simple_controller_state(),
    )

    mock_channels.get_actuated_control_values.return_value = None
    mock_channels.get_manual_controls.return_value = None

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))

    await module.tick(local_sensor_values)

    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.automation_mode == AutomationMode(mode="manual")
    assert controller_state.control_mode is None
    assert mock_channels.get_actuated_control_values.called
    # The manual controls keep the initial value: without actuated feedback
    # there is nothing to seed them with.
    assert controller_state.manual_values == initial_control_values


async def test_tick_publishes_actuated_echo_when_not_advisory(
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """While the AMCS is not in advisory mode the module must still publish.

    It echoes the actuated values.
    """
    actuated = simple_control_values(flow=6.0)

    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )

    mock_channels.get_actuated_control_values.return_value = actuated

    module = module_factory()

    control_values, _ = await module.tick(manual_values)

    assert control_values == actuated
    assert mock_channels.send_control_values.await_args == mock.call(actuated)
    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.manual_values == actuated


async def test_tick_publishes_the_automation_mode_it_took(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_control.control.return_value = (
        simple_control_values(flow=9.0),
        simple_controller_state(),
    )

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))

    await module.tick(advisory_sensor_values)

    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.automation_mode == AutomationMode(mode="automatic")


async def test_tick_publishes_manual_when_automatic_is_refused(
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """Without AMCS advisory a switch to automatic is not taken.

    The published automation mode shows it.
    """
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))

    await module.tick(manual_values)

    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.automation_mode == AutomationMode(mode="manual")


async def test_tick_publishes_the_actuated_control_values(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    actuated = simple_control_values(flow=6.0)
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_channels.get_actuated_control_values.return_value = actuated

    module = module_factory()

    await module.tick(advisory_sensor_values)

    assert mock_channels.send_actuated_control_values.await_args == mock.call(actuated)


async def test_compute_runs_control_on_the_given_actuated_values_and_sends_nothing(
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    actuated = simple_control_values(flow=6.0)
    non_advisory_sensor_values = simple_non_advisory_values(flow=2.0)

    module = module_factory()

    tick = module.compute(non_advisory_sensor_values, actuated)

    assert tick.sensor_values is non_advisory_sensor_values
    assert tick.actuated_control_values is actuated
    assert tick.control_values is actuated
    assert tick.controller_state.automation_mode == AutomationMode(mode="manual")
    assert not mock_channels.get_actuated_control_values.called
    assert mock_channels.send_computed_values.await_count == 0
    assert mock_channels.send_control_values.await_count == 0
    assert mock_channels.send_controller_state.await_count == 0
    assert mock_channels.send_actuated_control_values.await_count == 0


async def test_send_control_updates_sends_what_the_tick_holds(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_channels.get_actuated_control_values.return_value = None
    actuated = simple_control_values(flow=6.0)

    module = module_factory()
    tick = module.compute(advisory_sensor_values, actuated)

    await module.send_control_updates(tick)

    mock_channels.send_computed_values.assert_awaited_once_with(advisory_sensor_values)
    mock_channels.send_control_values.assert_awaited_once_with(tick.control_values)
    mock_channels.send_controller_state.assert_awaited_once_with(tick.controller_state)
    mock_channels.send_actuated_control_values.assert_awaited_once_with(actuated)


async def test_tick_publishes_no_control_values_before_any_are_actuated(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_channels.get_actuated_control_values.return_value = None

    module = module_factory()

    await module.tick(advisory_sensor_values)

    assert not mock_channels.send_actuated_control_values.called


async def test_tick_sends_no_commands_until_the_values_are_known(
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    actuated = simple_control_values(flow=6.0)
    mock_channels.get_actuated_control_values.return_value = None

    module = module_factory()
    [start_from_actuated] = (
        mock_channels.on_first_actuated_control_values.call_args.args
    )

    await module.tick(None)
    assert mock_channels.send_control_values.await_count == 0
    assert mock_channels.send_controller_state.await_count == 1

    mock_channels.get_actuated_control_values.return_value = actuated
    start_from_actuated(actuated)
    await module.tick(None)
    assert mock_channels.send_control_values.await_args == mock.call(actuated)


async def test_manual_starts_from_the_first_actuated_values(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    first = simple_control_values(flow=6.0)
    module = module_factory()
    [start_from_actuated] = (
        mock_channels.on_first_actuated_control_values.call_args.args
    )

    start_from_actuated(first)
    mock_channels.get_actuated_control_values.return_value = simple_control_values(
        flow=7.0
    )
    control_values, _ = await module.tick(advisory_sensor_values)

    assert control_values == first


async def test_control_values_set_becomes_the_manual_controls(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    requested = simple_control_values(flow=5.0)
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_channels.get_control_values_set.return_value = requested

    module = module_factory()

    await module.sync_control_channels_state()
    control_values, _ = await module.tick(advisory_sensor_values)

    assert control_values == requested
    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.manual_values == requested


async def test_automatic_control_rebuilds_and_returns_first_control_tick(
    advisory_sensor_values: mock.Mock,
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    mock_description: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    initial = simple_control_values(flow=1.0)
    actuated = simple_control_values(flow=6.0)
    fresh_values = simple_control_values(flow=9.0)
    mock_control.initial.return_value = (initial, simple_controller_state())
    mock_control.control.return_value = (fresh_values, simple_controller_state())
    mock_channels.get_actuated_control_values.return_value = actuated

    module = module_factory()
    assert mock_description.control.call_count == 1  # initial build

    manual_control_values, _ = await module.tick(manual_values)
    module.set_automation_mode(AutomationMode(mode="automatic"))
    automatic_control_values, _ = await module.tick(advisory_sensor_values)

    assert manual_control_values == actuated
    assert mock_description.control.call_count == 2  # rebuilt on engage
    assert mock_control.control.call_args_list == [mock.call(advisory_sensor_values)]
    assert automatic_control_values == fresh_values
    assert automatic_control_values != initial
    assert automatic_control_values != actuated


async def test_parameters_changed_while_manual_survive_engage():
    module = make_module(channels=make_async_channels())
    module._control.update_parameters(ConfigurableParameters(setpoint=77.0))

    module.set_automation_mode(AutomationMode(mode="automatic"))
    _, controller_state = await module.tick(simple_advisory_values(flow=2.0))

    assert controller_state.parameters.setpoint == 77.0


async def test_starting_parameters_carry_into_the_first_automatic_tick():
    module = make_module(
        parameters=ConfigurableParameters(setpoint=77.0), automation_mode="automatic"
    )

    _, controller_state = await module.tick(simple_advisory_values(flow=2.0))

    assert controller_state.parameters.setpoint == 77.0


async def test_automatic_to_manual_snaps_to_actuated_while_advisory(
    advisory_sensor_values: mock.Mock,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """Flipping to manual while advisory resumes from actuated values."""
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    auto_values = simple_control_values(flow=8.0)
    actuated = simple_control_values(flow=6.0)
    mock_control.control.return_value = (auto_values, simple_controller_state())

    module = module_factory()
    module.set_automation_mode(AutomationMode(mode="automatic"))
    assert (await module.tick(advisory_sensor_values))[0] == auto_values

    module.set_automation_mode(AutomationMode(mode="manual"))
    mock_channels.get_actuated_control_values.return_value = actuated
    control_values, _ = await module.tick(advisory_sensor_values)

    assert control_values == actuated
    controller_state = mock_channels.send_controller_state.await_args.args[0]
    assert controller_state.manual_values == actuated


async def test_disable_warning_names_module(
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """When the advisory mode for a model is disabled, a warning is triggered."""
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )

    mock_channels.get_actuated_control_values.return_value = simple_control_values(
        flow=6.0
    )

    module = module_factory(name="dummy")

    await module.tick(simple_advisory_values(flow=1.0))
    with capture_logs() as logs:
        await module.tick(manual_values)

    assert any(
        entry["event"]
        == "AMCS advisory was disabled, forcing manual mode and echoing actuated values from AMCS"
        and entry["log_level"] == "warning"
        and entry["module"] == "dummy"
        for entry in logs
    )


async def test_stale_automation_mode_not_reapplied_after_advisory_return(
    advisory_sensor_values: mock.Mock,
    manual_values: SimpleInOut,
    mock_channels: mock.Mock,
    mock_control: mock.Mock,
    module_factory: SimpleModuleFactory,
):
    """A consumed `automatic` command must not switch to automatic after an advisory loss forced manual mode."""
    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    mock_control.control.return_value = (
        simple_control_values(flow=9.0),
        simple_controller_state(),
    )
    mock_channels.get_automation_modes.side_effect = [
        AutomationMode(mode="automatic"),
        None,
        None,
    ]
    mock_channels.get_actuated_control_values.return_value = simple_control_values(
        flow=6.0
    )

    module = module_factory()

    await module.sync_control_channels_state()
    _, controller_state = await module.tick(advisory_sensor_values)
    assert controller_state.automation_mode == AutomationMode(mode="automatic")

    await module.sync_control_channels_state()
    _, controller_state = await module.tick(manual_values)
    assert controller_state.automation_mode == AutomationMode(mode="manual")

    await module.sync_control_channels_state()
    _, controller_state = await module.tick(advisory_sensor_values)
    assert controller_state.automation_mode == AutomationMode(mode="manual")


async def test_tick_without_sensors_echoes_actuated(manual_values: SimpleInOut):
    """A sensor gap publishes the last actuated values."""
    channels = make_async_channels()
    actuated = simple_control_values(flow=6.0)
    channels.get_actuated_control_values.return_value = actuated

    module = make_module(channels=channels)

    control_values, _ = await module.tick(manual_values)
    assert control_values == actuated

    control_values, _ = await module.tick(None)
    assert control_values == actuated


async def test_tick_without_sensors_publishes_the_current_parameters_and_modes():
    """A sensor gap publishes the parameters and modes the module has.

    Not the automatic control's initial ones.
    """
    channels = make_async_channels()
    module = make_module(channels=channels)
    module._control.update_parameters(ConfigurableParameters(setpoint=77.0))
    module.set_automation_mode(AutomationMode(mode="automatic"))
    await module.tick(simple_advisory_values(flow=2.0))

    await module.tick(None)

    controller_state = channels.send_controller_state.await_args.args[0]
    assert controller_state.automation_mode == AutomationMode(mode="automatic")
    assert controller_state.parameters.setpoint == 77.0


async def test_tick_always_updates_heartbeat_timestamp(manual_values: SimpleInOut):
    channels = make_async_channels()
    module = make_module(channels=channels)

    timestamps = set()

    control_values, _ = await module.tick(manual_values)
    timestamps.add(control_values.external_available.since.value)

    control_values, _ = await module.tick(manual_values)
    timestamps.add(control_values.external_available.since.value)

    control_values, _ = await module.tick(None)
    timestamps.add(control_values.external_available.since.value)

    assert len(timestamps) == 3


def test_module_gives_its_alarms_its_clock(
    mock_control: mock.Mock, mock_description: mock.Mock, mock_channels: mock.Mock
):
    def clock() -> datetime:
        return datetime(2026, 1, 1, tzinfo=UTC)

    mock_control.initial.return_value = (
        simple_control_values(flow=1.0),
        simple_controller_state(),
    )
    Module("test", description=mock_description, channels=mock_channels, time_fn=clock)

    assert mock_description.alarms.call_args_list == [mock.call(clock)]
