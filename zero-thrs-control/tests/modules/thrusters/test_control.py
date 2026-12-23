from collections.abc import Callable
from datetime import timedelta

import pytest

from tests.helpers.controllers import integral
from tests.modules.thrusters.conftest import ThrustersRunner, ThrustersSimulation
from thrs.control.modules.thrusters.control import (
    RECOVERY_MIX_LOWER_BOUND,
    RECOVERY_MIX_UPPER_BOUND,
    ThrustersControl,
    ThrustersControllerState,
    ThrustersParameters,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
    ThrustersSimulationInputs,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.simulation import HeatSource, Pcs
from thrs.input_output.definitions.units import MINIMUM_PUMP_DUTYPOINT, PcsMode

OFF = HeatSource(heat_flow=Stamped.stamp(0))
# The FMU's supply starts at 30 °C and stays above it in these scenarios.
_OVERHEATING_BELOW_FMU_SUPPLY = {
    "overheat_supply_temperature": 25,
    "maximum_supply_temperature": 24,
    "recovery_temperature": 23,
    "warmup_temperature": 22,
    "cooling_temperature": 21,
}


def _pcs(mode: PcsMode | None, current: Pcs) -> Pcs:
    return Pcs(mode=Stamped.stamp(mode)) if mode is not None else current


def _with_thrusters(
    simulation_inputs: ThrustersSimulationInputs,
    pcs_mode: PcsMode | None = None,
    aft: HeatSource | None = None,
    fwd: HeatSource | None = None,
    *,
    pcs_aft: PcsMode | None = None,
    pcs_fwd: PcsMode | None = None,
) -> ThrustersSimulationInputs:
    """`pcs_mode` sets both pods' mode; `pcs_aft` and `pcs_fwd` override one pod."""
    return simulation_inputs.model_copy(
        update={
            "thrusters_pcs_aft": _pcs(
                pcs_aft if pcs_aft is not None else pcs_mode,
                simulation_inputs.thrusters_pcs_aft,
            ),
            "thrusters_pcs_fwd": _pcs(
                pcs_fwd if pcs_fwd is not None else pcs_mode,
                simulation_inputs.thrusters_pcs_fwd,
            ),
            "thrusters_thruster_aft": aft or simulation_inputs.thrusters_thruster_aft,
            "thrusters_thruster_fwd": fwd or simulation_inputs.thrusters_thruster_fwd,
        }
    )


def _flowcontrol_valves(control_values: ThrustersControlValues) -> list[float]:
    return [
        control_values.thrusters_flowcontrol_aft.setpoint.value,
        control_values.thrusters_flowcontrol_fwd.setpoint.value,
    ]


def _flowcontrol_valves_at_least(
    minimum_opening: float,
) -> Callable[
    [ThrustersSensorValues, ThrustersControlValues, ThrustersControllerState], None
]:
    def check(
        _: ThrustersSensorValues,
        control_values: ThrustersControlValues,
        __: ThrustersControllerState,
    ) -> None:
        assert min(_flowcontrol_valves(control_values)) >= minimum_opening

    return check


def _switch_valves(control_values: ThrustersControlValues) -> list[float]:
    return [
        control_values.thrusters_switch_aft.setpoint.value,
        control_values.thrusters_switch_fwd.setpoint.value,
        control_values.thrusters_switch_recovery.setpoint.value,
    ]


_SEAWATER_COOLING_LAYOUT = [Valve.SWITCH_A, Valve.SWITCH_A, Valve.CLOSED]
_RECOVERY_LAYOUT = [Valve.SWITCH_B, Valve.SWITCH_B, Valve.OPEN]


def _modes(runner: ThrustersRunner) -> list[str]:
    return runner.mode_transitions(lambda mode: mode.mode)


def test_idle(runner: ThrustersRunner, simulation_inputs: ThrustersSimulationInputs):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )

    for sensor_values, control_values, _ in runner.ticks_for(timedelta(minutes=2)):
        assert not control_values.thrusters_pump1.on.value
        assert not control_values.thrusters_pump2.on.value
        assert sensor_values.thrusters_flow_recovery.flow.value == pytest.approx(
            0, abs=0.1
        )

    assert _modes(runner) == ["idle"]


def test_warmup_until_mix_opens(runner: ThrustersRunner, control: ThrustersControl):
    minimum_flow = control.parameters.thrusters_minimum_flow

    def check_warmup(
        sensor_values: ThrustersSensorValues,
        control_values: ThrustersControlValues,
        controller_state: ThrustersControllerState,
    ):
        if control.mode.is_warmup:
            assert controller_state.thrusters_aft_flow_controller.target.value == (
                minimum_flow
            )
            assert controller_state.thrusters_fwd_flow_controller.target.value == (
                minimum_flow
            )
            assert not (
                controller_state.thrusters_aft_recovery_temperature_controller.enabled.value
            )
            assert not (
                controller_state.thrusters_fwd_recovery_temperature_controller.enabled.value
            )
            recovery_temperature = (
                sensor_values.thrusters_temperature_recovery.temperature.value
            )
            if (
                recovery_temperature is None
                or recovery_temperature < control.parameters.warmup_temperature
            ):
                assert (
                    control_values.thrusters_mix_recovery.setpoint.value
                    == pytest.approx(Valve.MIXING_B_TO_AB, abs=1e-2)
                )

    _, control_values, controller_state = runner.run_until(
        lambda *_: control.mode.is_recovery,
        within=timedelta(minutes=10),
        check=check_warmup,
    )

    assert control_values.thrusters_mix_recovery.setpoint.value > (
        RECOVERY_MIX_UPPER_BOUND
    )
    assert controller_state.thrusters_aft_recovery_temperature_controller.enabled.value
    assert controller_state.thrusters_fwd_recovery_temperature_controller.enabled.value
    assert _modes(runner) == ["idle", "warmup", "recovery"]


def test_recovery_temperature(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    sensor_values, *_ = runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_temperature_recovery.temperature.value
            == pytest.approx(control.parameters.recovery_temperature, abs=2)
        ),
        stable_for=timedelta(minutes=2),
        within=timedelta(minutes=20),
    )

    assert _modes(runner) == ["idle", "warmup", "recovery"]
    assert (
        sensor_values.thrusters_temperature_supply.temperature.value
        < sensor_values.thrusters_temperature_aft.temperature.value
    )
    assert (
        sensor_values.thrusters_temperature_supply.temperature.value
        < sensor_values.thrusters_temperature_fwd.temperature.value
    )

    simulation_outputs = runner.simulation_outputs
    assert simulation_outputs is not None
    assert simulation_outputs.thrusters_pcm_return.flow.value == pytest.approx(
        simulation_outputs.thrusters_pcm_supply.flow.value, abs=1e-2
    )
    assert sensor_values.thrusters_flow_recovery.flow.value == pytest.approx(
        simulation_outputs.thrusters_pcm_return.flow.value, abs=1e-2
    )
    assert (
        simulation_outputs.thrusters_pcm_return.temperature.value
        > simulation_inputs.thrusters_pcm_supply.temperature.value
    )


def test_recovery_gives_the_hotter_thruster_more_flow(
    runner: ThrustersRunner, control: ThrustersControl
):
    """Each recovery temperature controller sets its own branch's flow Target.

    The aft thruster makes about twice the fwd one's heat, so it needs more flow.
    """
    *_, controller_state = runner.run_until_stable(
        lambda sensor_values, *_: (
            control.mode.is_recovery
            and sensor_values.thrusters_temperature_recovery.temperature.value
            == pytest.approx(control.parameters.recovery_temperature, abs=2)
        ),
        stable_for=timedelta(minutes=2),
        within=timedelta(minutes=20),
    )

    assert (
        controller_state.thrusters_aft_flow_controller.target.value
        > controller_state.thrusters_fwd_flow_controller.target.value
    )


def test_recovery_zeroes_the_flow_target_of_a_thruster_that_stops(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    """A thruster that stops during recovery drops out of the cascade."""
    runner.run_until(lambda *_: control.mode.is_recovery, within=timedelta(minutes=20))

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, aft=OFF, pcs_aft=PcsMode.SAILING)
    )
    *_, controller_state = runner.run_until(
        lambda sensor_values, *_: not sensor_values.thrusters_pcs_aft.running,
        within=timedelta(minutes=1),
    )

    assert control.mode.is_recovery
    assert controller_state.thrusters_aft_flow_controller.target.value == 0
    assert controller_state.thrusters_fwd_flow_controller.target.value > 0


def test_recovery_single_thruster(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, aft=OFF, pcs_aft=PcsMode.SAILING)
    )

    sensor_values, control_values, controller_state = runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_temperature_recovery.temperature.value
            == pytest.approx(
                control.parameters.recovery_temperature,
                abs=5,  # TODO: tune control to decrease error margin and warm-up time
            )
        ),
        stable_for=timedelta(minutes=2),
        within=timedelta(minutes=20),
    )

    assert control.mode.is_recovery
    assert not controller_state.thrusters_aft_flow_controller.enabled.value
    assert control_values.thrusters_flowcontrol_aft.setpoint.value == (
        control.parameters.flowcontrol_minimum_opening
    )
    assert sensor_values.thrusters_flow_fwd.flow.value > 0


def test_recovery_falls_back_to_warmup(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.run_until(lambda *_: control.mode.is_recovery, within=timedelta(minutes=10))

    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            aft=HeatSource(heat_flow=Stamped.stamp(1)),
            fwd=HeatSource(heat_flow=Stamped.stamp(1)),
        )
    )
    _, control_values, controller_state = runner.run_until(
        lambda *_: control.mode.is_warmup, within=timedelta(minutes=20)
    )

    assert control_values.thrusters_mix_recovery.setpoint.value < (
        RECOVERY_MIX_LOWER_BOUND
    )
    assert controller_state.thrusters_aft_flow_controller.target.value == (
        control.parameters.thrusters_minimum_flow
    )
    assert controller_state.thrusters_fwd_flow_controller.target.value == (
        control.parameters.thrusters_minimum_flow
    )
    assert not (
        controller_state.thrusters_aft_recovery_temperature_controller.enabled.value
    )

    runner.run(60)

    assert _modes(runner) == ["idle", "warmup", "recovery", "warmup"]


def test_both_pods_sailing_keep_the_pumps_off_with_the_flow_control_valves_at_the_minimum_opening(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )

    for sensor_values, control_values, _ in runner.ticks_for(timedelta(minutes=2)):
        assert not control_values.thrusters_pump1.on.value
        assert not control_values.thrusters_pump2.on.value
        assert sensor_values.thrusters_flow_aft.flow.value == pytest.approx(0, abs=0.1)
        assert sensor_values.thrusters_flow_fwd.flow.value == pytest.approx(0, abs=0.1)

    assert (
        _flowcontrol_valves(control_values)
        == [control.parameters.flowcontrol_minimum_opening] * 2
    )
    assert _modes(runner) == ["idle", "standby"]


def test_standby_follows_a_changed_flow_control_valve_minimum_opening(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(lambda *_: control.mode.is_standby, within=timedelta(minutes=1))

    control.update_parameters(
        control.parameters.model_copy(update={"flowcontrol_minimum_opening": 0.3})
    )
    _, control_values, _ = runner.tick()

    assert _flowcontrol_valves(control_values) == [0.3] * 2


def test_pods_going_from_propulsion_to_sailing_cool_down_into_standby(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    minimum_opening = control.parameters.flowcontrol_minimum_opening
    runner.run_until(
        lambda *_: control.mode.is_recovery,
        within=timedelta(minutes=10),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    _, control_values, _ = runner.run_until(
        lambda *_: control.mode.is_standby,
        within=timedelta(minutes=15),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )

    assert not control_values.thrusters_pump1.on.value
    assert not control_values.thrusters_pump2.on.value
    assert _flowcontrol_valves(control_values) == [minimum_opening] * 2
    assert _modes(runner) == ["idle", "warmup", "recovery", "cooldown", "standby"]


def test_a_pod_starting_from_sailing_warms_up_while_the_other_pod_sails(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    minimum_opening = control.parameters.flowcontrol_minimum_opening
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(lambda *_: control.mode.is_standby, within=timedelta(minutes=1))

    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            fwd=OFF,
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.SAILING,
        )
    )
    _, control_values, controller_state = runner.run_until(
        lambda s, *_: (
            s.thrusters_flow_aft.flow.value
            == pytest.approx(control.parameters.thrusters_minimum_flow, abs=0.5)
        ),
        within=timedelta(minutes=5),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )

    assert control.mode.is_warmup
    assert control_values.thrusters_pump1.on.value
    assert controller_state.thrusters_aft_flow_controller.enabled.value
    assert not controller_state.thrusters_fwd_flow_controller.enabled.value
    assert control_values.thrusters_flowcontrol_fwd.setpoint.value == minimum_opening
    assert _modes(runner) == ["idle", "standby", "warmup"]


def test_both_pods_switched_off_from_sailing_go_idle(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(lambda *_: control.mode.is_standby, within=timedelta(minutes=1))

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )
    _, control_values, _ = runner.tick()

    assert _flowcontrol_valves(control_values) == [Valve.OPEN, Valve.OPEN]
    assert _modes(runner) == ["idle", "standby", "idle"]


def test_a_pod_maneuvering_from_sailing_cools_from_standby(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(lambda *_: control.mode.is_standby, within=timedelta(minutes=1))

    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            fwd=OFF,
            pcs_aft=PcsMode.MANEUVERING,
            pcs_fwd=PcsMode.SAILING,
        )
    )
    _, control_values, controller_state = runner.tick()

    assert control_values.thrusters_pump1.on.value
    assert controller_state.thrusters_aft_flow_controller.enabled.value
    assert not controller_state.thrusters_fwd_flow_controller.enabled.value
    assert _modes(runner) == ["idle", "standby", "cooling"]


def test_a_pod_restarting_during_cooldown_warms_up_again(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.run_until(lambda *_: control.mode.is_recovery, within=timedelta(minutes=10))
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(
        lambda *_: control.mode.mode == "cooldown", within=timedelta(minutes=1)
    )

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.PROPULSION)
    )
    _, control_values, _ = runner.tick()

    assert control_values.thrusters_pump1.on.value
    assert _modes(runner) == ["idle", "warmup", "recovery", "cooldown", "warmup"]


def test_a_maneuvering_pod_cools_both_pods_while_the_other_runs_in_propulsion(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs, pcs_aft=PcsMode.MANEUVERING, pcs_fwd=PcsMode.PROPULSION
        )
    )

    _, _, controller_state = runner.run(30)

    assert controller_state.thrusters_aft_flow_controller.enabled.value
    assert controller_state.thrusters_fwd_flow_controller.enabled.value
    assert _modes(runner) == ["idle", "cooling"]


def test_a_pod_starting_while_the_other_maneuvers_gets_cooling_flow(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            fwd=OFF,
            pcs_aft=PcsMode.MANEUVERING,
            pcs_fwd=PcsMode.SAILING,
        )
    )
    _, _, sailing_state = runner.run(30)
    assert not sailing_state.thrusters_fwd_flow_controller.enabled.value

    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            pcs_aft=PcsMode.MANEUVERING,
            pcs_fwd=PcsMode.PROPULSION,
        )
    )
    _, _, controller_state = runner.run_until(
        lambda _, __, state: state.thrusters_fwd_flow_controller.enabled.value,
        within=timedelta(minutes=1),
    )

    assert controller_state.thrusters_fwd_flow_controller.enabled.value
    assert controller_state.thrusters_fwd_flow_controller.target.value == (
        control.parameters.cooling_flow
    )
    assert _modes(runner) == ["idle", "cooling"]


def test_pods_going_from_maneuvering_to_propulsion_warm_up_after_cooling(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )
    runner.run(30)

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.PROPULSION)
    )
    runner.run_until(lambda *_: control.mode.is_warmup, within=timedelta(minutes=1))

    assert _modes(runner) == ["idle", "cooling", "warmup"]


def test_an_overheat_during_propulsion_cools_until_it_clears(
    runner: ThrustersRunner,
    control: ThrustersControl,
):
    default_parameters = control.parameters
    control.update_parameters(
        ThrustersParameters.model_validate(
            default_parameters.model_dump() | _OVERHEATING_BELOW_FMU_SUPPLY
        )
    )

    for _ in runner.ticks_for(timedelta(minutes=2)):
        assert control.mode.mode == "cooling"

    control.update_parameters(default_parameters)
    runner.tick()

    assert _modes(runner) == ["idle", "cooling", "warmup"]


def _overheating_parameters(
    parameters: ThrustersParameters,
) -> ThrustersParameters:
    # At the default minimum opening the FMU passes more than the cooling flow
    # through a valve, so closing them fully lets each flow reach its target.
    return ThrustersParameters.model_validate(
        parameters.model_dump()
        | _OVERHEATING_BELOW_FMU_SUPPLY
        | {"flowcontrol_minimum_opening": 0}
    )


def _both_flows_at(
    flow: float,
) -> Callable[
    [ThrustersSensorValues, ThrustersControlValues, ThrustersControllerState], bool
]:
    def at(sensor_values: ThrustersSensorValues, *_: object) -> bool:
        return sensor_values.thrusters_flow_aft.flow.value == pytest.approx(
            flow, abs=1
        ) and sensor_values.thrusters_flow_fwd.flow.value == pytest.approx(flow, abs=1)

    return at


@pytest.mark.parametrize(
    ("pcs_mode", "resting_mode", "modes"),
    [
        (PcsMode.SAILING, "standby", ["idle", "standby", "cooldown", "standby"]),
        (PcsMode.OFF, "idle", ["idle", "cooldown", "idle"]),
    ],
    ids=["sailing", "off"],
)
def test_an_overheat_without_a_running_pod_cools_both_pods_with_seawater_in_cooldown(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
    pcs_mode: PcsMode,
    resting_mode: str,
    modes: list[str],
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, pcs_mode, aft=OFF, fwd=OFF)
    )
    runner.run_until(
        lambda *_: control.mode.mode == resting_mode, within=timedelta(minutes=1)
    )
    default_parameters = control.parameters
    control.update_parameters(_overheating_parameters(default_parameters))

    for _, control_values, _ in runner.ticks_for(timedelta(minutes=1)):
        assert control_values.thrusters_pump1.on.value
        assert not control_values.thrusters_pump2.on.value
    _, control_values, controller_state = runner.run_until_stable(
        _both_flows_at(control.parameters.cooling_flow),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _switch_valves(control_values) == _SEAWATER_COOLING_LAYOUT
    assert controller_state.thrusters_aft_flow_controller.enabled.value
    assert controller_state.thrusters_fwd_flow_controller.enabled.value

    control.update_parameters(default_parameters)
    runner.run_until(
        lambda *_: control.mode.mode == resting_mode, within=timedelta(minutes=5)
    )

    assert _modes(runner) == modes


def _hottest_thruster(sensor_values: ThrustersSensorValues) -> float:
    return max(
        sensor_values.thrusters_temperature_aft.temperature.value,
        sensor_values.thrusters_temperature_fwd.temperature.value,
    )


@pytest.mark.parametrize(
    ("pcs_mode", "resting_mode", "modes"),
    [
        (PcsMode.SAILING, "standby", ["idle", "standby", "cooldown"]),
        (PcsMode.OFF, "idle", ["idle", "cooldown"]),
    ],
    ids=["sailing", "off"],
)
def test_a_cooldown_during_an_overheat_goes_on_while_the_thrusters_read_cooled_down(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
    pcs_mode: PcsMode,
    resting_mode: str,
    modes: list[str],
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, pcs_mode, aft=OFF, fwd=OFF)
    )
    runner.run_until(
        lambda *_: control.mode.mode == resting_mode, within=timedelta(minutes=1)
    )
    control.update_parameters(_overheating_parameters(control.parameters))
    # The circulating pump warms the supply, and the thrusters follow it a few
    # tenths of a kelvin behind.
    sensor_values, *_ = runner.run_until(
        lambda sensor_values, *_: (
            sensor_values.thrusters_temperature_supply.temperature.value
            - _hottest_thruster(sensor_values)
            > 0.2
        ),
        within=timedelta(minutes=3),
    )
    supply = sensor_values.thrusters_temperature_supply.temperature.value
    gap = supply - _hottest_thruster(sensor_values)
    cooling_temperature = supply - gap * 2 / 3
    control.update_parameters(
        control.parameters.model_copy(
            update={
                "overheat_supply_temperature": supply - gap / 3,
                "maximum_supply_temperature": cooling_temperature,
                "recovery_temperature": cooling_temperature,
                "warmup_temperature": cooling_temperature,
                "cooling_temperature": cooling_temperature,
            }
        )
    )

    overheating_and_cooled_down_ticks = 0
    for sensor_values, control_values, _ in runner.ticks_for(timedelta(seconds=30)):
        assert control_values.thrusters_pump1.on.value
        assert not control_values.thrusters_pump2.on.value
        if (
            sensor_values.thrusters_temperature_supply.temperature.value
            > control.parameters.overheat_supply_temperature
            and _hottest_thruster(sensor_values) < cooling_temperature
        ):
            overheating_and_cooled_down_ticks += 1

    assert overheating_and_cooled_down_ticks > 0
    assert _modes(runner) == modes


@pytest.mark.parametrize(
    "pcs_mode", [PcsMode.SAILING, PcsMode.OFF], ids=["sailing", "off"]
)
def test_pods_stopping_during_an_overheat_cool_both_pods_with_seawater_in_cooldown(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
    pcs_mode: PcsMode,
):
    control.update_parameters(_overheating_parameters(control.parameters))
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            fwd=OFF,
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.SAILING,
        )
    )
    _, _, cooling_state = runner.run(30)
    assert not cooling_state.thrusters_fwd_flow_controller.enabled.value

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, pcs_mode, aft=OFF, fwd=OFF)
    )
    _, control_values, controller_state = runner.run_until_stable(
        _both_flows_at(control.parameters.cooling_flow),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _switch_valves(control_values) == _SEAWATER_COOLING_LAYOUT
    assert controller_state.thrusters_aft_flow_controller.enabled.value
    assert controller_state.thrusters_fwd_flow_controller.enabled.value
    assert _modes(runner) == ["idle", "cooling", "cooldown"]


def test_a_cooldown_without_an_overheat_keeps_the_recovery_layout_and_cools_the_pod_that_ran(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, aft=OFF, pcs_aft=PcsMode.SAILING)
    )
    runner.run_until(lambda *_: control.mode.is_recovery, within=timedelta(minutes=20))

    def check_cooldown(
        _: ThrustersSensorValues,
        control_values: ThrustersControlValues,
        controller_state: ThrustersControllerState,
    ) -> None:
        if control.mode.mode == "cooldown":
            assert _switch_valves(control_values) == _RECOVERY_LAYOUT
            assert not controller_state.thrusters_aft_flow_controller.enabled.value
            assert controller_state.thrusters_fwd_flow_controller.enabled.value

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.SAILING, aft=OFF, fwd=OFF)
    )
    runner.run_until(
        lambda *_: control.mode.is_standby,
        within=timedelta(minutes=15),
        check=check_cooldown,
    )

    assert _modes(runner) == ["idle", "warmup", "recovery", "cooldown", "standby"]


def test_cooling_dumps_heat_to_seawater(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )

    sensor_values, *_ = runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_flow_recovery.flow.value
            == pytest.approx(0, abs=1e-2)
        ),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _modes(runner) == ["idle", "cooling"]
    assert (
        sensor_values.thrusters_temperature_supply.temperature.value
        < sensor_values.thrusters_temperature_aft.temperature.value
    )
    assert (
        sensor_values.thrusters_temperature_supply.temperature.value
        < sensor_values.thrusters_temperature_fwd.temperature.value
    )

    simulation_outputs = runner.simulation_outputs
    assert simulation_outputs is not None
    assert simulation_outputs.thrusters_pcm_supply.flow.value == pytest.approx(
        0, abs=1e-2
    )
    assert simulation_outputs.thrusters_pcm_return.flow.value == pytest.approx(
        0, abs=1e-2
    )
    assert (
        simulation_inputs.thrusters_seawater_supply.temperature.value
        < simulation_outputs.thrusters_seawater_return.temperature.value
    )


@pytest.mark.parametrize(
    ("aft_active", "fwd_active"), [(True, True), (False, True)], ids=["both", "fwd"]
)
def test_flow_cooling(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
    aft_active: bool,
    fwd_active: bool,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            PcsMode.MANEUVERING,
            aft=None if aft_active else OFF,
            fwd=None if fwd_active else OFF,
            pcs_aft=None if aft_active else PcsMode.SAILING,
            pcs_fwd=None if fwd_active else PcsMode.SAILING,
        )
    )
    cooling_flow = 20
    # The FMU's flow control valves pass much of the flow at the default minimum
    # opening, so closing them fully lets the flows reach their targets.
    control.update_parameters(
        control.parameters.model_copy(
            update={"cooling_flow": cooling_flow, "flowcontrol_minimum_opening": 0}
        )
    )

    def expected_flow(active: bool) -> float:
        return cooling_flow if active else 0

    runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_flow_aft.flow.value
            == pytest.approx(expected_flow(aft_active), abs=1)
            and sensor_values.thrusters_flow_fwd.flow.value
            == pytest.approx(expected_flow(fwd_active), abs=1)
        ),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _modes(runner) == ["idle", "cooling"]


def test_flow_cooling_one_pod_at_the_default_minimum_opening(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs,
            fwd=OFF,
            pcs_aft=PcsMode.MANEUVERING,
            pcs_fwd=PcsMode.SAILING,
        )
    )
    cooling_flow = control.parameters.cooling_flow

    _, control_values, _ = runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_flow_aft.flow.value
            == pytest.approx(cooling_flow, abs=1)
        ),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert control_values.thrusters_flowcontrol_fwd.setpoint.value == (
        control.parameters.flowcontrol_minimum_opening
    )
    assert _modes(runner) == ["idle", "cooling"]


def test_heat_dump_with_cold_sea(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs.model_copy(
                update={
                    "thrusters_seawater_supply": simulation_inputs.thrusters_seawater_supply.model_copy(
                        update={"temperature": Stamped.stamp(10)}
                    )
                }
            ),
            PcsMode.MANEUVERING,
        )
    )

    runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_temperature_supply.temperature.value
            == pytest.approx(control.parameters.cooling_temperature, abs=1)
        ),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=10),
    )

    assert _modes(runner) == ["idle", "cooling"]


def test_heat_dump_with_hot_sea(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(
            simulation_inputs.model_copy(
                update={
                    "thrusters_seawater_supply": simulation_inputs.thrusters_seawater_supply.model_copy(
                        update={"temperature": Stamped.stamp(45)}
                    )
                }
            ),
            PcsMode.MANEUVERING,
        )
    )

    runner.run_until_stable(
        lambda sensor_values, *_: (
            sensor_values.thrusters_mix_exchanger.position_rel.value
            == pytest.approx(Valve.MIXING_B_TO_AB, abs=1e-4)
        ),
        stable_for=timedelta(seconds=30),
        within=timedelta(minutes=10),
    )

    assert _modes(runner) == ["idle", "cooling"]


def test_cooldown(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    control.update_parameters(
        control.parameters.model_copy(update={"cooling_flow": 20})
    )
    runner.run_until(lambda *_: control.mode.is_recovery, within=timedelta(minutes=10))

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )

    def check_cooldown(
        _,
        control_values: ThrustersControlValues,
        controller_state: ThrustersControllerState,
    ):
        if control.mode.mode == "cooldown":
            assert control_values.thrusters_mix_recovery.setpoint.value == (
                Valve.MIXING_B_TO_AB
            )
            assert controller_state.thrusters_aft_flow_controller.target.value == (
                control.parameters.cooling_flow
            )
            assert controller_state.thrusters_fwd_flow_controller.target.value == (
                control.parameters.cooling_flow
            )

    runner.run_until(
        lambda *_: control.mode.is_idle,
        within=timedelta(minutes=15),
        check=check_cooldown,
    )

    for sensor_values, control_values, _ in runner.ticks_for(timedelta(seconds=30)):
        assert control.mode.is_idle
        assert (
            sensor_values.thrusters_temperature_aft.temperature.value
            < control.parameters.cooling_temperature
        )
        assert (
            sensor_values.thrusters_temperature_fwd.temperature.value
            < control.parameters.cooling_temperature
        )
        assert not control_values.thrusters_pump1.on.value
        assert not control_values.thrusters_pump2.on.value

    assert _modes(runner) == ["idle", "warmup", "recovery", "cooldown", "idle"]


def _with_cold_sea(
    simulation_inputs: ThrustersSimulationInputs,
) -> ThrustersSimulationInputs:
    return simulation_inputs.model_copy(
        update={
            "thrusters_seawater_supply": simulation_inputs.thrusters_seawater_supply.model_copy(
                update={"temperature": Stamped.stamp(10)}
            )
        }
    )


def _cool_until_idle(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
) -> tuple[ThrustersControlValues, ThrustersControlValues]:
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )
    _, cooling_values, _ = runner.run(600)
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )
    _, idle_values, _ = runner.run_until(
        lambda *_: control.mode.is_idle, within=timedelta(minutes=30)
    )
    return cooling_values, idle_values


def test_a_restart_starts_the_heat_dump_and_flow_balance_from_the_valve_positions_left(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    control.update_parameters(
        control.parameters.model_copy(
            update={"cooling_flow": 20, "heat_dump_tuning": (0.01, 0.001, 0)}
        )
    )
    cold_sea_inputs = _with_cold_sea(simulation_inputs)
    _, idle_values = _cool_until_idle(runner, control, cold_sea_inputs)
    heat_dump_position = idle_values.thrusters_mix_exchanger.setpoint.value
    assert 0.1 < heat_dump_position < 0.95
    assert idle_values.thrusters_flowcontrol_aft.setpoint.value == Valve.OPEN
    assert idle_values.thrusters_flowcontrol_fwd.setpoint.value == Valve.OPEN

    runner.update_simulation_inputs(
        _with_thrusters(cold_sea_inputs, PcsMode.PROPULSION)
    )
    _, _, warmup_state = runner.tick()

    assert integral(warmup_state.thrusters_heat_dump_controller) == pytest.approx(
        heat_dump_position
    )
    assert integral(warmup_state.thrusters_aft_flow_controller) == pytest.approx(
        Valve.OPEN
    )
    assert integral(warmup_state.thrusters_fwd_flow_controller) == pytest.approx(
        Valve.OPEN
    )
    assert _modes(runner) == ["idle", "cooling", "cooldown", "idle", "warmup"]


def test_a_pump_started_again_starts_from_its_minimum_dutypoint(
    runner: ThrustersRunner,
    control: ThrustersControl,
    simulation_inputs: ThrustersSimulationInputs,
):
    control.update_parameters(
        control.parameters.model_copy(update={"cooling_flow": 20})
    )
    first_cooling_values, _ = _cool_until_idle(runner, control, simulation_inputs)
    assert first_cooling_values.thrusters_pump1.on.value
    assert first_cooling_values.thrusters_pump1.dutypoint.value > 0.3
    second_cooling_values, _ = _cool_until_idle(runner, control, simulation_inputs)
    assert second_cooling_values.thrusters_pump2.on.value

    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )
    _, restarted_values, restarted_state = runner.tick()

    assert restarted_values.thrusters_pump1.on.value
    assert integral(restarted_state.thrusters_pump_controller) == pytest.approx(
        MINIMUM_PUMP_DUTYPOINT
    )
    assert _modes(runner) == [
        "idle",
        "cooling",
        "cooldown",
        "idle",
        "cooling",
        "cooldown",
        "idle",
        "cooling",
    ]


def test_engaging_while_idle_stops_the_pumps_at_minimum_and_opens_the_flow_control_valves(
    runner: ThrustersRunner,
    simulation: ThrustersSimulation,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )
    applied = ThrustersControlValues.initial()
    applied.thrusters_pump1.on = Stamped.stamp(True)
    applied.thrusters_pump1.dutypoint = Stamped.stamp(0.5)
    applied.thrusters_pump2.on = Stamped.stamp(True)
    applied.thrusters_pump2.dutypoint = Stamped.stamp(0.6)
    applied.thrusters_flowcontrol_aft.setpoint = Stamped.stamp(0.3)

    runner.engage(ThrustersControl(ThrustersParameters(), simulation.time, applied))
    _, control_values, _ = runner.tick()

    assert not control_values.thrusters_pump1.on.value
    assert not control_values.thrusters_pump2.on.value
    assert [
        control_values.thrusters_pump1.dutypoint.value,
        control_values.thrusters_pump2.dutypoint.value,
    ] == [MINIMUM_PUMP_DUTYPOINT, MINIMUM_PUMP_DUTYPOINT]
    assert control_values.thrusters_flowcontrol_aft.setpoint.value == Valve.OPEN
    assert control_values.thrusters_flowcontrol_fwd.setpoint.value == Valve.OPEN
    assert _modes(runner) == ["idle"]


def test_engaging_while_cooling_continues_one_pump_from_the_applied_values_and_stops_the_other(
    runner: ThrustersRunner,
    simulation: ThrustersSimulation,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )
    _, applied, _ = runner.run_until_stable(
        lambda s, *_: s.thrusters_flow_aft.flow.value > 1,
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )
    assert applied.thrusters_pump1.on.value
    assert applied.thrusters_pump1.dutypoint.value > MINIMUM_PUMP_DUTYPOINT
    applied.thrusters_pump2.on = Stamped.stamp(True)
    applied.thrusters_pump2.dutypoint = Stamped.stamp(0.7)

    runner.engage(ThrustersControl(ThrustersParameters(), simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert control_values.thrusters_pump2.on.value
    assert not control_values.thrusters_pump1.on.value
    assert control_values.thrusters_pump1.dutypoint.value == MINIMUM_PUMP_DUTYPOINT
    assert integral(controller_state.thrusters_pump_controller) == pytest.approx(0.7)
    assert integral(controller_state.thrusters_heat_dump_controller) == pytest.approx(
        applied.thrusters_mix_exchanger.setpoint.value
    )
    assert _modes(runner) == ["idle", "cooling"]


def test_engaging_while_cooling_starts_a_stopped_pump_from_its_minimum_dutypoint(
    runner: ThrustersRunner,
    simulation: ThrustersSimulation,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.MANEUVERING)
    )
    applied = ThrustersControlValues.initial()
    applied.thrusters_pump1.dutypoint = Stamped.stamp(0.6)

    runner.engage(ThrustersControl(ThrustersParameters(), simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert control_values.thrusters_pump1.on.value
    assert not control_values.thrusters_pump2.on.value
    assert integral(controller_state.thrusters_pump_controller) == pytest.approx(
        MINIMUM_PUMP_DUTYPOINT
    )
    assert _modes(runner) == ["idle", "cooling"]
