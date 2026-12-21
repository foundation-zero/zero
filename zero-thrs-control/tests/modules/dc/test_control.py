from datetime import timedelta

import pytest

from tests.helpers.controllers import integral, integral_after_one_second
from tests.modules.dc.conftest import (
    CONVERTER_GROUPS,
    UGRIDS,
    ConverterGroup,
    DcRunner,
    DcSimulation,
)
from thrs.control.modules.dc.control import DcControl, DcControllerState, DcParameters
from thrs.control.modules.dc.io import (
    DcControlValues,
    DcSensorValues,
    DcSimulationInputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.simulation import Boundary
from thrs.input_output.definitions.units import MINIMUM_PUMP_DUTYPOINT


def _other_groups(group: ConverterGroup) -> list[ConverterGroup]:
    return [other for other in CONVERTER_GROUPS if other != group]


def test_every_group_stays_idle_without_running_converters(
    runner: DcRunner, simulation_inputs_inactive: DcSimulationInputs
):
    runner.update_simulation_inputs(simulation_inputs_inactive)

    for sensor_values, control_values, _ in runner.ticks_for(timedelta(minutes=5)):
        for group in CONVERTER_GROUPS:
            assert not group.pump(control_values).on.value
            for branch in group.branches:
                assert (
                    group.switch(control_values, branch).setpoint.value == Valve.CLOSED
                )
                assert group.flow(sensor_values, branch) < 0.1

    for group in CONVERTER_GROUPS:
        assert runner.mode_transitions(group.mode) == ["idle"]


@pytest.mark.parametrize("all_running", [False, True], ids=["one", "all"])
def test_each_running_converter_gets_the_flow_setpoint(
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
    all_running: bool,
):
    running = tuple(group.branches) if all_running else (1,)
    stopped = [branch for branch in group.branches if branch not in running]

    def check_others_closed(
        sensor_values: DcSensorValues,
        control_values: DcControlValues,
        _: DcControllerState,
    ):
        for branch in stopped:
            assert group.switch(control_values, branch).setpoint.value == Valve.CLOSED
            assert group.flow(sensor_values, branch) < 0.1
        for other in _other_groups(group):
            assert not other.pump(control_values).on.value

    def at_flow_setpoint(sensor_values: DcSensorValues, *_: object) -> bool:
        return all(
            group.flow(sensor_values, branch)
            == pytest.approx(group.flow_setpoint, abs=0.2)
            for branch in running
        )

    runner.update_simulation_inputs(
        group.with_running(simulation_inputs_inactive, *running)
    )
    runner.run_until(
        at_flow_setpoint, within=timedelta(minutes=8), check=check_others_closed
    )
    for sensor_values, control_values, controller_state in runner.ticks_for(
        timedelta(minutes=2)
    ):
        check_others_closed(sensor_values, control_values, controller_state)
        assert at_flow_setpoint(sensor_values)
        assert group.pump(control_values).on.value

    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]
    for other in _other_groups(group):
        assert runner.mode_transitions(other.mode) == ["idle"]


def test_the_group_recirculates_until_its_warmup_temperature_then_feeds_the_ring(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    control.update_parameters(
        DcParameters(
            recovery_temperature=50,
            warmup_temperature=45,
        )
    )
    runner.update_simulation_inputs(group.with_running(simulation_inputs_inactive, 1))

    sensor_values, *_ = runner.run_until(
        lambda _, control_values, __: (
            group.mix(control_values).setpoint.value != Valve.MIXING_B_TO_AB
        ),
        within=timedelta(minutes=30),
    )
    assert group.return_temperature(sensor_values, 1) == pytest.approx(45, abs=1.5)

    runner.run_until_stable(
        lambda sensor_values, control_values, _: (
            group.mix(control_values).setpoint.value == Valve.MIXING_A_TO_AB
            and sensor_values.dc_temperature_recovery.temperature.value
            == pytest.approx(50, abs=1.5)
        ),
        stable_for=timedelta(minutes=10),
        within=timedelta(minutes=60),
    )

    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_recovery_holds_the_recovery_temperature(control: DcControl, runner: DcRunner):
    control.update_parameters(
        DcParameters(
            recovery_temperature=45,
            warmup_temperature=40,
        )
    )

    runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.dc_temperature_recovery.temperature.value
            == pytest.approx(45, abs=1)
        ),
        stable_for=timedelta(minutes=10),
        within=timedelta(minutes=60),
    )

    for group in CONVERTER_GROUPS:
        assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_the_heat_dump_holds_the_maximum_supply_temperature_when_recovery_takes_no_heat(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
):
    control.update_parameters(
        DcParameters(
            recovery_temperature=50,
            warmup_temperature=45,
            maximum_supply_temperature=55,
        )
    )
    runner.update_simulation_inputs(
        UGRIDS.with_running(simulation_inputs_inactive, *UGRIDS.branches).model_copy(
            update={
                "dc_dhw_supply": Boundary(
                    temperature=Stamped.stamp(60), flow=Stamped.stamp(20)
                )
            }
        )
    )

    runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.dc_temperature_supply.temperature.value
            == pytest.approx(55, abs=0.7)
        ),
        stable_for=timedelta(minutes=10),
        within=timedelta(minutes=40),
    )

    assert runner.mode_transitions(UGRIDS.mode) == ["idle", "recovery"]


def test_idle_holds_the_mix_at_its_idle_position_after_recovery(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    control.update_parameters(
        DcParameters(
            warmup_temperature=45,
            idle_mix_position=0.3,
        )
    )
    runner.update_simulation_inputs(
        group.with_running(simulation_inputs_inactive, *group.branches)
    )
    runner.run_until(
        lambda _, control_values, __: group.mix(control_values).setpoint.value > 0.5,
        within=timedelta(minutes=35),
    )

    runner.update_simulation_inputs(simulation_inputs_inactive)
    runner.run_until(
        lambda *_: group.mode(control.mode) == "idle",
        within=timedelta(seconds=70),
    )
    for _, control_values, _ in runner.ticks_for(timedelta(minutes=5)):
        assert group.mix(control_values).setpoint.value == 0.3
        assert not group.pump(control_values).on.value
        for branch in group.branches:
            assert group.switch(control_values, branch).setpoint.value == Valve.CLOSED

    assert runner.mode_transitions(group.mode) == ["idle", "recovery", "idle"]


def test_a_stopped_converter_keeps_its_flow_for_the_run_on(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    minimum_flow = 0.8 * group.flow_setpoint
    control.update_parameters(DcParameters(converter_run_on=120))
    runner.update_simulation_inputs(
        group.with_running(simulation_inputs_inactive, 1, 2)
    )
    runner.run_until_stable(
        lambda sensor_values, *_: group.flow(sensor_values, 1) > minimum_flow,
        stable_for=timedelta(seconds=30),
        within=timedelta(minutes=5),
    )

    runner.update_simulation_inputs(group.with_running(simulation_inputs_inactive, 2))
    for sensor_values, control_values, _ in runner.ticks_for(timedelta(seconds=115)):
        assert group.switch(control_values, 1).setpoint.value == Valve.OPEN
        assert group.flow(sensor_values, 1) > minimum_flow
    runner.run_until(
        lambda _, control_values, __: (
            group.switch(control_values, 1).setpoint.value == Valve.CLOSED
        ),
        within=timedelta(seconds=10),
    )
    runner.run_until(
        lambda sensor_values, *_: group.flow(sensor_values, 1) < 0.1,
        within=timedelta(minutes=3),
    )

    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_the_pump_keeps_running_for_the_run_on_after_the_last_converter_stops(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    minimum_flow = 0.8 * group.flow_setpoint
    control.update_parameters(DcParameters(converter_run_on=120))
    runner.update_simulation_inputs(group.with_running(simulation_inputs_inactive, 1))
    runner.run_until_stable(
        lambda sensor_values, *_: group.flow(sensor_values, 1) > minimum_flow,
        stable_for=timedelta(seconds=30),
        within=timedelta(minutes=5),
    )

    runner.update_simulation_inputs(simulation_inputs_inactive)
    for sensor_values, control_values, _ in runner.ticks_for(timedelta(seconds=115)):
        assert group.mode(control.mode) == "recovery"
        assert group.pump(control_values).on.value
        assert group.flow(sensor_values, 1) > minimum_flow
    runner.run_until(
        lambda *_: group.mode(control.mode) == "idle",
        within=timedelta(seconds=10),
    )

    assert runner.mode_transitions(group.mode) == ["idle", "recovery", "idle"]


def test_a_restart_within_the_run_on_keeps_the_converter_cooled(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    running = group.with_running(simulation_inputs_inactive, 1)
    runner.update_simulation_inputs(running)
    runner.run_until(
        lambda *_: group.mode(control.mode) == "recovery",
        within=timedelta(seconds=5),
    )

    runner.update_simulation_inputs(simulation_inputs_inactive)
    for _ in runner.ticks_for(timedelta(seconds=45)):
        pass
    runner.update_simulation_inputs(running)
    for _, control_values, _ in runner.ticks_for(timedelta(minutes=2)):
        assert group.switch(control_values, 1).setpoint.value == Valve.OPEN

    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_a_starting_group_starts_its_warmup_mix_from_the_idle_position(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    control.update_parameters(DcParameters(idle_mix_position=0.3))
    runner.update_simulation_inputs(simulation_inputs_inactive)
    _, idle_values, _ = runner.run(10)
    assert group.mix(idle_values).setpoint.value == 0.3

    runner.update_simulation_inputs(group.with_running(simulation_inputs_inactive, 1))
    _, _, recovery_state = runner.tick()

    assert group.warmup_mix_controller(recovery_state).enabled.value
    assert integral(group.warmup_mix_controller(recovery_state)) == pytest.approx(0.3)
    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_a_restarted_group_starts_its_pump_from_the_minimum_dutypoint(
    control: DcControl,
    runner: DcRunner,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    control.update_parameters(DcParameters(converter_run_on=10))
    running = group.with_running(simulation_inputs_inactive, *group.branches)
    runner.update_simulation_inputs(running)
    _, running_values, _ = runner.run(300)
    assert group.pump(running_values).dutypoint.value > 0.3
    runner.update_simulation_inputs(simulation_inputs_inactive)
    runner.run_until(
        lambda *_: group.mode(control.mode) == "idle",
        within=timedelta(seconds=20),
    )

    runner.update_simulation_inputs(running)
    _, restarted_values, restarted_state = runner.tick()

    assert group.pump(restarted_values).on.value
    assert integral(group.pump_controller(restarted_state)) == pytest.approx(
        MINIMUM_PUMP_DUTYPOINT
    )
    assert runner.mode_transitions(group.mode) == [
        "idle",
        "recovery",
        "idle",
        "recovery",
    ]


def test_engaging_without_running_converters_stops_the_pumps(
    runner: DcRunner,
    simulation: DcSimulation,
    simulation_inputs_inactive: DcSimulationInputs,
):
    runner.update_simulation_inputs(simulation_inputs_inactive)
    applied = DcControlValues.initial()
    UGRIDS.pump(applied).on = Stamped.stamp(True)
    UGRIDS.pump(applied).dutypoint = Stamped.stamp(0.7)

    runner.engage(DcControl(DcParameters(), simulation.time, applied))
    _, control_values, _ = runner.tick()

    assert not UGRIDS.pump(control_values).on.value
    assert runner.mode_transitions(UGRIDS.mode) == ["idle"]


def test_engaging_while_converters_run_starts_a_stopped_pump_from_its_minimum_dutypoint(
    runner: DcRunner,
    simulation: DcSimulation,
    simulation_inputs_inactive: DcSimulationInputs,
    group: ConverterGroup,
):
    runner.update_simulation_inputs(
        group.with_running(simulation_inputs_inactive, *group.branches)
    )
    applied = DcControlValues.initial()
    group.pump(applied).dutypoint = Stamped.stamp(0.7)

    runner.engage(DcControl(DcParameters(), simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert group.pump(control_values).on.value
    assert integral(group.pump_controller(controller_state)) == pytest.approx(
        MINIMUM_PUMP_DUTYPOINT
    )
    assert runner.mode_transitions(group.mode) == ["idle", "recovery"]


def test_engaging_while_converters_run_continues_from_the_applied_values(
    runner: DcRunner,
    simulation: DcSimulation,
    simulation_inputs_inactive: DcSimulationInputs,
):
    runner.update_simulation_inputs(
        UGRIDS.with_running(simulation_inputs_inactive, *UGRIDS.branches)
    )
    runner.run_until(
        lambda s, *_: all(
            UGRIDS.flow(s, branch) == pytest.approx(UGRIDS.flow_setpoint, abs=0.2)
            for branch in UGRIDS.branches
        ),
        within=timedelta(minutes=8),
    )
    _, applied, _ = runner.run(1)
    applied.dc_mix_exchanger.setpoint = Stamped.stamp(0.5)
    applied.dc_mix_recovery.setpoint = Stamped.stamp(0.5)

    runner.engage(DcControl(DcParameters(), simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert UGRIDS.pump(control_values).on.value
    assert integral(controller_state.dc_ugrids_pump_controller) == pytest.approx(
        UGRIDS.pump(applied).dutypoint.value
    )
    assert integral(controller_state.dc_ugrids_warmup_mix_controller) == pytest.approx(
        UGRIDS.mix(applied).setpoint.value
    )
    assert integral(controller_state.dc_heat_dump_controller) == pytest.approx(
        integral_after_one_second(
            applied.dc_mix_exchanger.setpoint.value,
            controller_state.dc_heat_dump_controller,
        )
    )
    assert integral(controller_state.dc_recovery_mix_controller) == pytest.approx(
        integral_after_one_second(
            applied.dc_mix_recovery.setpoint.value,
            controller_state.dc_recovery_mix_controller,
        )
    )
    assert runner.mode_transitions(UGRIDS.mode) == ["idle", "recovery"]
