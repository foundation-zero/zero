from collections.abc import Callable
from datetime import timedelta

import pytest

from tests.modules.thrusters.conftest import ThrustersRunner, ThrustersSimulation
from thrs.control.modules.thrusters.control import (
    RECOVERY_MIX_LOWER_BOUND,
    RECOVERY_MIX_UPPER_BOUND,
    ThrustersControl,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
    ThrustersSimulationInputs,
)
from thrs.control.modules.thrusters.state import (
    ThrustersControllerState,
    ThrustersParameters,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.simulation import Pcs, Thruster
from thrs.input_output.definitions.units import PcsMode

OFF = Thruster(heat_flow=Stamped.stamp(0))


def _pcs(mode: PcsMode | None, current: Pcs) -> Pcs:
    return Pcs(mode=Stamped.stamp(mode)) if mode is not None else current


def _with_thrusters(
    simulation_inputs: ThrustersSimulationInputs,
    pcs_mode: PcsMode | None = None,
    aft: Thruster | None = None,
    fwd: Thruster | None = None,
    *,
    pcs_aft: PcsMode | None = None,
    pcs_fwd: PcsMode | None = None,
) -> ThrustersSimulationInputs:
    """`pcs_mode` sets both pods' mode; `pcs_aft` and `pcs_fwd` override one pod."""
    return simulation_inputs.model_copy(
        update={
            "thrusters_pcs_aft": _pcs(
                pcs_aft or pcs_mode, simulation_inputs.thrusters_pcs_aft
            ),
            "thrusters_pcs_fwd": _pcs(
                pcs_fwd or pcs_mode, simulation_inputs.thrusters_pcs_fwd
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
            aft=Thruster(heat_flow=Stamped.stamp(1)),
            fwd=Thruster(heat_flow=Stamped.stamp(1)),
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

    assert not control_values.thrusters_pump1.on.value
    assert not control_values.thrusters_pump2.on.value
    assert _modes(runner) == ["idle", "standby", "idle"]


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
    # The FMU's flow-control valves pass much of the flow at the default minimum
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


def _integral(controller_values: PidControllerValues) -> float:
    _, integral, _ = controller_values.components.value
    return integral


def test_engaging_while_idle_stops_the_pumps_and_opens_the_flow_control_valves(
    runner: ThrustersRunner,
    simulation: ThrustersSimulation,
    simulation_inputs: ThrustersSimulationInputs,
):
    runner.update_simulation_inputs(
        _with_thrusters(simulation_inputs, PcsMode.OFF, aft=OFF, fwd=OFF)
    )
    applied = ThrustersControlValues.initial()
    applied.thrusters_pump2.on = Stamped.stamp(True)
    applied.thrusters_flowcontrol_aft.setpoint = Stamped.stamp(0.3)

    runner.engage(ThrustersControl(ThrustersParameters(), simulation.time, applied))
    _, control_values, _ = runner.tick()

    assert not control_values.thrusters_pump1.on.value
    assert not control_values.thrusters_pump2.on.value
    assert control_values.thrusters_flowcontrol_aft.setpoint.value == Valve.OPEN
    assert control_values.thrusters_flowcontrol_fwd.setpoint.value == Valve.OPEN
    assert _modes(runner) == ["idle"]


def test_engaging_while_cooling_keeps_one_pump_and_continues_from_the_applied_values(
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
    applied.thrusters_pump2.on = Stamped.stamp(True)
    applied.thrusters_pump2.dutypoint = Stamped.stamp(0.7)

    runner.engage(ThrustersControl(ThrustersParameters(), simulation.time, applied))
    _, control_values, controller_state = runner.tick()

    assert control_values.thrusters_pump2.on.value
    assert not control_values.thrusters_pump1.on.value
    assert _integral(controller_state.thrusters_pump_controller) == pytest.approx(0.7)
    assert _integral(controller_state.thrusters_heat_dump_controller) == pytest.approx(
        applied.thrusters_mix_exchanger.setpoint.value
    )
    assert _modes(runner) == ["idle", "cooling"]
