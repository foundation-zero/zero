from collections.abc import Callable
from datetime import datetime, timedelta

import pytest

from tests.modules.drives.conftest import (
    AFT_DRIVE_HEAT,
    FWD_DRIVE_HEAT,
    SHOREPOWER_HEAT,
    DrivesRunner,
    DrivesSimulation,
    drives_inputs,
)
from thrs.control.modules.drives.control import DrivesControl
from thrs.control.modules.drives.io import (
    DrivesControlValues,
    DrivesSensorValues,
    DrivesSimulationInputs,
)
from thrs.control.modules.drives.state import (
    DrivesControllerState,
    DrivesControlMode,
    DrivesParameters,
    PropulsionDrivesControlMode,
)
from thrs.input_output.base import Stamped
from thrs.input_output.definitions.control import Valve
from thrs.input_output.definitions.controllers import PidControllerValues
from thrs.input_output.definitions.units import MINIMUM_PUMP_DUTYPOINT, PcsMode

# The FMU's converters pass 20 l/min below the duty point that pushes flow through
# them on board, so tests of the flow setpoint lower that minimum.
FMU_FLOW_PARAMETERS = DrivesParameters(
    shorepower_minimum_pump_dutypoint=MINIMUM_PUMP_DUTYPOINT
)
RUNNING_PCS_MODES = [PcsMode.PROPULSION, PcsMode.MANEUVERING, PcsMode.REGENERATION]


def _shorepower(mode: DrivesControlMode) -> str:
    return mode.shorepower.mode


def _drives(mode: DrivesControlMode) -> str:
    return mode.drives.mode


def _drives_mode(
    controller_state: DrivesControllerState,
) -> PropulsionDrivesControlMode:
    assert controller_state.control_mode is not None
    return controller_state.control_mode.drives


def _aft_flow(sensor_values: DrivesSensorValues) -> float:
    return (
        sensor_values.drives_flow_propdrive_aft1.flow.value
        + sensor_values.drives_flow_propdrive_aft2.flow.value
    )


def _fwd_flow(sensor_values: DrivesSensorValues) -> float:
    return (
        sensor_values.drives_flow_propdrive_fwd1.flow.value
        + sensor_values.drives_flow_propdrive_fwd2.flow.value
    )


def _aft_switches(control_values: DrivesControlValues) -> list[float]:
    return [
        control_values.drives_switch_propdrive_aft1.setpoint.value,
        control_values.drives_switch_propdrive_aft2.setpoint.value,
    ]


def _fwd_switches(control_values: DrivesControlValues) -> list[float]:
    return [
        control_values.drives_switch_propdrive_fwd1.setpoint.value,
        control_values.drives_switch_propdrive_fwd2.setpoint.value,
    ]


def _shorepower_switches(control_values: DrivesControlValues) -> list[float]:
    return [
        control_values.drives_switch_shorepower_supply.setpoint.value,
        control_values.drives_switch_shorepower_return.setpoint.value,
    ]


def _flowcontrol_valves(control_values: DrivesControlValues) -> list[float]:
    return [
        control_values.drives_flowcontrol_propdrive_aft.setpoint.value,
        control_values.drives_flowcontrol_propdrive_fwd.setpoint.value,
    ]


def _flowcontrol_valves_at_least(
    minimum_opening: float,
) -> Callable[[DrivesSensorValues, DrivesControlValues, DrivesControllerState], None]:
    def check(
        _: DrivesSensorValues,
        control_values: DrivesControlValues,
        __: DrivesControllerState,
    ) -> None:
        assert min(_flowcontrol_valves(control_values)) >= minimum_opening

    return check


def _pumps_on(control_values: DrivesControlValues) -> list[bool]:
    return [control_values.drives_pump1.on.value, control_values.drives_pump2.on.value]


def _aft_return_above_supply(sensor_values: DrivesSensorValues) -> float:
    supply = sensor_values.drives_temperature_propdrives_aft_supply.temperature.value
    return max(
        sensor_values.drives_temperature_propdrive_aft1_return.temperature.value
        - supply,
        sensor_values.drives_temperature_propdrive_aft2_return.temperature.value
        - supply,
    )


def _fwd_return_above_supply(sensor_values: DrivesSensorValues) -> float:
    supply = sensor_values.drives_temperature_propdrives_fwd_supply.temperature.value
    return max(
        sensor_values.drives_temperature_propdrive_fwd1_return.temperature.value
        - supply,
        sensor_values.drives_temperature_propdrive_fwd2_return.temperature.value
        - supply,
    )


def test_without_shorepower_or_a_pod_on_the_pumps_stay_off_and_the_drive_valves_closed(
    runner: DrivesRunner,
):
    _, control_values, _ = runner.run(60)

    assert _pumps_on(control_values) == [False, False]
    assert _aft_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert _fwd_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert _shorepower_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert runner.mode_transitions(_shorepower) == ["idle"]
    assert runner.mode_transitions(_drives) == ["idle"]


def test_shorepower_is_cooled_at_its_flow_setpoint_with_the_drive_valves_closed(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))

    sensor_values, control_values, _ = runner.run_until_stable(
        lambda s, *_: s.drives_flow_shorepower.flow.value == pytest.approx(20, abs=0.5),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _pumps_on(control_values) == [True, False]
    assert _shorepower_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert _aft_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert _aft_flow(sensor_values) == pytest.approx(0, abs=0.01)
    assert runner.mode_transitions(_shorepower) == ["idle", "recovery"]


def test_shorepower_going_offline_stops_the_pump_and_closes_its_valves(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))
    runner.run(120)
    runner.update_simulation_inputs(drives_inputs())

    _, control_values, _ = runner.tick()

    assert _pumps_on(control_values) == [False, False]
    assert _shorepower_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert runner.mode_transitions(_shorepower) == ["idle", "recovery", "idle"]


def test_the_pumps_take_turns_and_only_the_running_pump_follows_the_flow_controller(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))
    runner.run(60)
    runner.update_simulation_inputs(drives_inputs())
    runner.run(5)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))

    _, control_values, _ = runner.run_until_stable(
        lambda s, *_: s.drives_flow_shorepower.flow.value == pytest.approx(20, abs=0.5),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _pumps_on(control_values) == [False, True]
    assert control_values.drives_pump2.dutypoint.value > MINIMUM_PUMP_DUTYPOINT


def test_shorepower_pump_idles_while_the_converters_draw_less_than_the_minimum_flow(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))
    sensor_values, control_values, _ = runner.run_until_stable(
        lambda s, *_: s.drives_flow_shorepower.flow.value == pytest.approx(20, abs=0.5),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )
    assert control_values.drives_pump1.dutypoint.value > MINIMUM_PUMP_DUTYPOINT

    # The FMU's converters don't throttle their own flow, so their closing is set
    # on the sensor values.
    control.update_parameters(
        FMU_FLOW_PARAMETERS.model_copy(
            update={"shorepower_minimum_pump_dutypoint": 0.4}
        )
    )
    closed = sensor_values.model_copy(deep=True)
    closed.drives_flow_shorepower.flow = Stamped.stamp(
        DrivesParameters().shorepower_minimum_flow - 0.1
    )
    idling_values, idling_state = control.control(closed)

    assert idling_values.drives_pump1.dutypoint.value == 0.4
    assert idling_values.drives_pump1.on.value
    assert not idling_state.drives_pump_controller_shorepower.enabled.value

    opened = sensor_values.model_copy(deep=True)
    opened.drives_flow_shorepower.flow = Stamped.stamp(5.0)
    _, controlling_state = control.control(opened)

    assert controlling_state.drives_pump_controller_shorepower.enabled.value


def test_shorepower_pump_keeps_at_least_its_minimum_dutypoint_above_the_minimum_flow(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(
        DrivesParameters(
            shorepower_flow_setpoint=0,
            shorepower_minimum_flow=0,
            shorepower_minimum_pump_dutypoint=0.6,
        )
    )
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))

    _, control_values, controller_state = runner.run_until_stable(
        lambda _, c, *__: c.drives_pump1.dutypoint.value == pytest.approx(0.6),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert controller_state.drives_pump_controller_shorepower.enabled.value
    assert control_values.drives_pump1.on.value


def test_a_running_pod_keeps_the_pump_at_the_shorepower_minimum_while_shorepower_is_on(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(
        DrivesParameters(
            propulsion_drives_flow_setpoint=0, shorepower_minimum_pump_dutypoint=0.6
        )
    )
    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT,
            pcs_aft=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )

    _, control_values, controller_state = runner.run_until_stable(
        lambda _, c, *__: c.drives_pump1.dutypoint.value == pytest.approx(0.6),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert controller_state.drives_pump_controller_propulsion.enabled.value
    assert control_values.drives_pump1.on.value
    assert runner.mode_transitions(_shorepower) == ["idle", "recovery"]


@pytest.mark.parametrize(
    "pump_controller", ["_pump_controller_shorepower", "_pump_controller_propulsion"]
)
@pytest.mark.parametrize(
    ("shorepower_mode", "floor"),
    [("recovery", 0.6), ("idle", MINIMUM_PUMP_DUTYPOINT)],
)
def test_the_pump_floor_is_the_shorepower_minimum_only_while_shorepower_is_cooled(
    pump_controller: str, shorepower_mode: str, floor: float
):
    # The FMU's drives and converters pass flow at any duty point, so which floor
    # applies is read from the controllers.
    control = DrivesControl(
        DrivesParameters(shorepower_minimum_pump_dutypoint=0.6), datetime.now
    )
    control._shorepower_state = shorepower_mode
    pump = getattr(control, pump_controller)

    pump(None)

    assert pump._output_limits == (floor, 1)


def test_drives_reading_warm_without_their_pod_on_get_no_flow(
    runner: DrivesRunner, control: DrivesControl
):
    sensor_values, *_ = runner.tick()

    # Without flow the simulated returns stay at the supply temperature; on board
    # a still branch or a sensor offset can read warmer.
    warm = sensor_values.model_copy(deep=True)
    supply = warm.drives_temperature_propdrives_aft_supply.temperature.value
    warm.drives_temperature_propdrive_aft1_return.temperature = Stamped.stamp(
        supply + 3
    )
    control_values, controller_state = control.control(warm)

    assert _pumps_on(control_values) == [False, False]
    assert _aft_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert _drives_mode(controller_state).is_idle


def test_a_sailing_pod_opens_its_switches_without_running_the_pump(
    runner: DrivesRunner, control: DrivesControl
):
    runner.update_simulation_inputs(drives_inputs(pcs_aft=PcsMode.SAILING))

    _, control_values, _ = runner.run(30)

    assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert (
        _flowcontrol_valves(control_values)
        == [control.parameters.flowcontrol_minimum_opening] * 2
    )
    assert _fwd_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert _pumps_on(control_values) == [False, False]
    assert runner.mode_transitions(_drives) == ["idle", "standby"]


@pytest.mark.parametrize("pcs_mode", RUNNING_PCS_MODES)
def test_a_running_aft_pod_is_cooled_at_its_flow_setpoint_with_the_fwd_side_closed(
    runner: DrivesRunner, pcs_mode: PcsMode
):
    runner.update_simulation_inputs(
        drives_inputs(pcs_aft=pcs_mode, aft_drive_heat=AFT_DRIVE_HEAT)
    )

    sensor_values, control_values, _ = runner.run_until_stable(
        lambda s, *_: _aft_flow(s) == pytest.approx(30, abs=1),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert _fwd_flow(sensor_values) == pytest.approx(0, abs=0.01)
    assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert (
        control_values.drives_flowcontrol_propdrive_fwd.setpoint.value
        == DrivesParameters().flowcontrol_minimum_opening
    )
    assert _pumps_on(control_values) == [True, False]
    assert runner.mode_transitions(_drives) == ["idle", "recovery"]


def test_two_running_pods_are_each_cooled_at_their_flow_setpoint(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(
        drives_inputs(
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
            fwd_drive_heat=FWD_DRIVE_HEAT,
        )
    )

    runner.run_until_stable(
        lambda s, *_: (
            _aft_flow(s) == pytest.approx(30, abs=1)
            and _fwd_flow(s) == pytest.approx(30, abs=1)
        ),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    assert runner.mode_transitions(_drives) == ["idle", "recovery"]


def test_shorepower_and_a_running_pod_are_cooled_at_the_same_time(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT,
            pcs_aft=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )

    _, control_values, controller_state = runner.run_until_stable(
        lambda s, *_: _aft_flow(s) > 5 and s.drives_flow_shorepower.flow.value > 5,
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )

    # The FMU models no pressures, so its converters don't limit their own flow and
    # the flows it reaches say little: assert that the pump serves the pods.
    assert controller_state.drives_aft_flow_controller.enabled.value
    assert controller_state.drives_aft_flow_controller.target.value == 30
    assert controller_state.drives_pump_controller_propulsion.enabled.value
    assert not controller_state.drives_pump_controller_shorepower.enabled.value
    assert (
        control_values.drives_flowcontrol_propdrive_fwd.setpoint.value
        == DrivesParameters().flowcontrol_minimum_opening
    )
    assert _shorepower_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert runner.mode_transitions(_shorepower) == ["idle", "recovery"]
    assert runner.mode_transitions(_drives) == ["idle", "recovery"]


@pytest.mark.parametrize(
    ("running", "switches", "return_above_supply"),
    [
        pytest.param(
            drives_inputs(pcs_aft=PcsMode.PROPULSION, aft_drive_heat=AFT_DRIVE_HEAT),
            _aft_switches,
            _aft_return_above_supply,
            id="aft",
        ),
        pytest.param(
            drives_inputs(pcs_fwd=PcsMode.PROPULSION, fwd_drive_heat=FWD_DRIVE_HEAT),
            _fwd_switches,
            _fwd_return_above_supply,
            id="fwd",
        ),
    ],
)
def test_a_stopped_pod_is_cooled_down_until_its_returns_are_near_its_supply(
    runner: DrivesRunner,
    running: DrivesSimulationInputs,
    switches: Callable[[DrivesControlValues], list[float]],
    return_above_supply: Callable[[DrivesSensorValues], float],
):
    runner.update_simulation_inputs(running)
    runner.run_until(
        lambda s, *_: return_above_supply(s) > 1.5,
        within=timedelta(minutes=10),
    )
    runner.update_simulation_inputs(drives_inputs())

    def flows_while_warm(
        sensor_values: DrivesSensorValues,
        control_values: DrivesControlValues,
        controller_state: DrivesControllerState,
    ) -> None:
        if _drives_mode(controller_state).is_cooldown:
            assert _pumps_on(control_values) == [True, False]
            assert switches(control_values) == [Valve.OPEN, Valve.OPEN]

    sensor_values, control_values, _ = runner.run_until(
        lambda _s, _c, cs: _drives_mode(cs).is_idle,
        within=timedelta(minutes=10),
        check=flows_while_warm,
    )

    assert return_above_supply(sensor_values) < 1
    assert _pumps_on(control_values) == [False, False]
    assert switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert runner.mode_transitions(_drives) == [
        "idle",
        "recovery",
        "cooldown",
        "idle",
    ]


def test_a_pod_stopped_while_the_other_runs_keeps_its_flow_until_its_drives_cooled(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(
        drives_inputs(
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
            fwd_drive_heat=FWD_DRIVE_HEAT,
        )
    )
    runner.run_until(
        lambda s, *_: _aft_return_above_supply(s) > 1.5,
        within=timedelta(minutes=10),
    )
    runner.update_simulation_inputs(
        drives_inputs(pcs_fwd=PcsMode.PROPULSION, fwd_drive_heat=FWD_DRIVE_HEAT)
    )

    def flows_while_warm(
        sensor_values: DrivesSensorValues,
        control_values: DrivesControlValues,
        _controller_state: DrivesControllerState,
    ) -> None:
        if _aft_return_above_supply(sensor_values) >= 1:
            assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]

    _, control_values, _ = runner.run_until(
        lambda _s, c, _cs: _aft_switches(c) == [Valve.CLOSED, Valve.CLOSED],
        within=timedelta(minutes=10),
        check=flows_while_warm,
    )

    assert (
        control_values.drives_flowcontrol_propdrive_aft.setpoint.value
        == DrivesParameters().flowcontrol_minimum_opening
    )
    assert _fwd_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert runner.mode_transitions(_drives) == ["idle", "recovery"]


def test_a_sailing_pod_keeps_its_valves_open_while_the_other_pod_runs(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(
        drives_inputs(
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.SAILING,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )

    _, control_values, _ = runner.run(30)

    assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert _fwd_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert runner.mode_transitions(_drives) == ["idle", "recovery"]


def test_a_pod_cooled_down_to_sailing_keeps_its_switches_open_and_its_flow_control_valve_at_the_minimum_opening(
    runner: DrivesRunner, control: DrivesControl
):
    minimum_opening = control.parameters.flowcontrol_minimum_opening
    runner.update_simulation_inputs(
        drives_inputs(pcs_aft=PcsMode.PROPULSION, aft_drive_heat=AFT_DRIVE_HEAT)
    )
    runner.run_until(
        lambda s, *_: _aft_return_above_supply(s) > 1.5,
        within=timedelta(minutes=10),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )
    runner.update_simulation_inputs(drives_inputs(pcs_aft=PcsMode.SAILING))

    _, control_values, _ = runner.run_until(
        lambda _s, _c, cs: (
            not _drives_mode(cs).is_cooldown and not _drives_mode(cs).is_recovery
        ),
        within=timedelta(minutes=10),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )

    assert _aft_switches(control_values) == [Valve.OPEN, Valve.OPEN]
    assert _flowcontrol_valves(control_values) == [minimum_opening] * 2
    assert _pumps_on(control_values) == [False, False]
    assert runner.mode_transitions(_drives) == [
        "idle",
        "recovery",
        "cooldown",
        "standby",
    ]


def test_a_sailing_pod_starting_opens_its_flow_control_valve_from_the_minimum_opening(
    runner: DrivesRunner, control: DrivesControl
):
    minimum_opening = control.parameters.flowcontrol_minimum_opening
    runner.update_simulation_inputs(drives_inputs(pcs_aft=PcsMode.SAILING))
    _, standby_values, _ = runner.run(30)
    assert _flowcontrol_valves(standby_values) == [minimum_opening] * 2

    runner.update_simulation_inputs(
        drives_inputs(pcs_aft=PcsMode.PROPULSION, aft_drive_heat=AFT_DRIVE_HEAT)
    )
    runner.run_until(
        lambda s, *_: _aft_flow(s) == pytest.approx(30, abs=1),
        within=timedelta(minutes=5),
        check=_flowcontrol_valves_at_least(minimum_opening),
    )

    assert runner.mode_transitions(_drives) == ["idle", "standby", "recovery"]


def test_flow_balancing_never_closes_a_flow_control_valve_below_the_minimum_opening(
    runner: DrivesRunner, control: DrivesControl
):
    runner.update_simulation_inputs(
        drives_inputs(
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
            fwd_drive_heat=FWD_DRIVE_HEAT,
        )
    )
    sensor_values, *_ = runner.run_until_stable(
        lambda s, *_: _aft_flow(s) == pytest.approx(30, abs=1),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=5),
    )
    # The FMU's pods are alike, so it never makes the balancing close one valve far:
    # the aft pod reads far more flow than its setpoint instead.
    aft_overflowing = sensor_values.model_copy(
        update={
            "drives_flow_propdrive_aft1": sensor_values.drives_flow_propdrive_aft1.model_copy(
                update={"flow": Stamped.stamp(100)}
            ),
            "drives_flow_propdrive_aft2": sensor_values.drives_flow_propdrive_aft2.model_copy(
                update={"flow": Stamped.stamp(100)}
            ),
        }
    )

    control_values, controller_state = control.control(aft_overflowing)

    minimum_opening = control.parameters.flowcontrol_minimum_opening
    assert controller_state.drives_aft_flow_controller.output.value == minimum_opening
    assert control_values.drives_flowcontrol_propdrive_aft.setpoint.value == (
        pytest.approx(minimum_opening, abs=0.05)
    )


def test_a_pod_restarted_during_cooldown_goes_back_to_recovery(runner: DrivesRunner):
    running = drives_inputs(pcs_aft=PcsMode.PROPULSION, aft_drive_heat=AFT_DRIVE_HEAT)
    runner.update_simulation_inputs(running)
    runner.run_until(
        lambda s, *_: _aft_return_above_supply(s) > 1.5,
        within=timedelta(minutes=10),
    )
    runner.update_simulation_inputs(drives_inputs(pcs_aft=PcsMode.OFF))
    runner.tick()
    runner.update_simulation_inputs(running)

    runner.run(30)

    assert runner.mode_transitions(_drives) == [
        "idle",
        "recovery",
        "cooldown",
        "recovery",
    ]


def _integral(controller_values: PidControllerValues) -> float:
    _, integral, _ = controller_values.components.value
    return integral


def test_a_pod_starting_takes_over_the_pump_at_the_shorepower_dutypoint(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT, pcs_aft=PcsMode.SAILING, pcs_fwd=PcsMode.SAILING
        )
    )
    _, standby_values, _ = runner.run_until_stable(
        lambda s, *_: s.drives_flow_shorepower.flow.value == pytest.approx(20, abs=0.5),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=10),
    )
    shorepower_dutypoint = standby_values.drives_pump1.dutypoint.value
    assert 0.2 < shorepower_dutypoint < 0.9

    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT,
            pcs_aft=PcsMode.PROPULSION,
            pcs_fwd=PcsMode.SAILING,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )
    _, _, recovery_state = runner.tick()

    assert recovery_state.drives_pump_controller_propulsion.enabled.value
    assert _integral(recovery_state.drives_pump_controller_propulsion) == pytest.approx(
        shorepower_dutypoint
    )
    assert runner.mode_transitions(_drives) == ["idle", "standby", "recovery"]


def test_a_pod_cooled_down_to_sailing_hands_the_pump_back_at_its_dutypoint(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT,
            pcs_aft=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )
    runner.run_until(
        lambda s, *_: _aft_return_above_supply(s) > 1.5,
        within=timedelta(minutes=10),
    )
    runner.update_simulation_inputs(
        drives_inputs(shorepower=SHOREPOWER_HEAT, pcs_aft=PcsMode.SAILING)
    )

    dutypoints: list[float] = []
    _, _, standby_state = runner.run_until(
        lambda *_: control.mode.drives.is_standby,
        within=timedelta(minutes=30),
        check=lambda _, c, *__: dutypoints.append(c.drives_pump1.dutypoint.value),
    )

    assert standby_state.drives_pump_controller_shorepower.enabled.value
    assert _integral(standby_state.drives_pump_controller_shorepower) == pytest.approx(
        dutypoints[-2]
    )
    assert runner.mode_transitions(_drives) == [
        "idle",
        "recovery",
        "cooldown",
        "standby",
    ]


def test_circulation_starts_the_heat_dump_from_its_mix_valve_position(
    runner: DrivesRunner,
):
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))

    _, control_values, controller_state = runner.tick()

    assert control_values.drives_pump1.on.value
    assert controller_state.drives_heat_dump_controller.enabled.value
    assert _integral(controller_state.drives_heat_dump_controller) == pytest.approx(
        Valve.MIXING_A_TO_AB
    )


def _engage(
    runner: DrivesRunner,
    simulation: DrivesSimulation,
    applied: DrivesControlValues,
    parameters: DrivesParameters,
) -> DrivesControl:
    engaged = DrivesControl(parameters, simulation.time, applied)
    runner.engage(engaged)
    return engaged


def test_engaging_during_shorepower_cooling_continues_from_the_applied_values(
    runner: DrivesRunner, control: DrivesControl, simulation: DrivesSimulation
):
    control.update_parameters(FMU_FLOW_PARAMETERS)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))
    _, applied, _ = runner.run_until_stable(
        lambda s, *_: s.drives_flow_shorepower.flow.value == pytest.approx(20, abs=0.5),
        stable_for=timedelta(minutes=1),
        within=timedelta(minutes=10),
    )
    assert applied.drives_pump1.dutypoint.value > 0.2

    _engage(runner, simulation, applied, FMU_FLOW_PARAMETERS)
    _, control_values, controller_state = runner.tick()

    assert control_values.drives_pump1.on.value
    assert not control_values.drives_pump2.on.value
    assert _integral(
        controller_state.drives_pump_controller_shorepower
    ) == pytest.approx(applied.drives_pump1.dutypoint.value)
    assert _integral(controller_state.drives_heat_dump_controller) == pytest.approx(
        applied.drives_mix_exchanger.setpoint.value
    )
    assert _integral(controller_state.drives_recovery_mix_controller) == pytest.approx(
        applied.drives_mix_recovery.setpoint.value
    )
    assert runner.mode_transitions(_shorepower) == ["idle", "recovery"]


def test_engaging_keeps_the_running_pump_and_stops_the_other(
    runner: DrivesRunner, simulation: DrivesSimulation
):
    applied = DrivesControlValues.initial()
    applied.drives_pump1.on = Stamped.stamp(True)
    applied.drives_pump2.on = Stamped.stamp(True)
    applied.drives_pump2.dutypoint = Stamped.stamp(0.7)
    runner.update_simulation_inputs(drives_inputs(shorepower=SHOREPOWER_HEAT))
    runner.tick()

    _engage(runner, simulation, applied, FMU_FLOW_PARAMETERS)
    _, control_values, controller_state = runner.tick()

    assert control_values.drives_pump2.on.value
    assert not control_values.drives_pump1.on.value
    assert _integral(
        controller_state.drives_pump_controller_shorepower
    ) == pytest.approx(0.7)


def test_engaging_without_anything_to_cool_stops_the_pumps_and_closes_the_switches(
    runner: DrivesRunner, simulation: DrivesSimulation
):
    applied = DrivesControlValues.initial()
    applied.drives_pump1.on = Stamped.stamp(True)
    applied.drives_pump1.dutypoint = Stamped.stamp(0.8)
    for switch in (
        applied.drives_switch_shorepower_supply,
        applied.drives_switch_shorepower_return,
    ):
        switch.setpoint = Stamped.stamp(Valve.OPEN)

    _engage(runner, simulation, applied, DrivesParameters())
    _, control_values, _ = runner.tick()

    assert not control_values.drives_pump1.on.value
    assert not control_values.drives_pump2.on.value
    assert _shorepower_switches(control_values) == [Valve.CLOSED, Valve.CLOSED]
    assert runner.mode_transitions(_shorepower) == ["idle"]
    assert runner.mode_transitions(_drives) == ["idle"]


def test_shorepower_holds_the_supply_at_its_maximum_while_a_pod_runs(
    runner: DrivesRunner, control: DrivesControl
):
    control.update_parameters(
        DrivesParameters(
            shorepower_maximum_supply_temperature=25,
            shorepower_recovery_temperature=24,
        )
    )
    runner.update_simulation_inputs(
        drives_inputs(
            shorepower=SHOREPOWER_HEAT,
            pcs_aft=PcsMode.PROPULSION,
            aft_drive_heat=AFT_DRIVE_HEAT,
        )
    )

    _, _, controller_state = runner.run_until_stable(
        lambda s, *_: (
            s.drives_temperature_supply.temperature.value == pytest.approx(25, abs=1)
        ),
        stable_for=timedelta(minutes=2),
        within=timedelta(minutes=15),
    )

    assert controller_state.drives_heat_dump_controller.target.value == 25


def test_without_shorepower_the_supply_and_recovery_follow_the_propulsion_temperatures(
    runner: DrivesRunner, control: DrivesControl
):
    parameters = DrivesParameters(
        shorepower_maximum_supply_temperature=45,
        shorepower_recovery_temperature=40,
        propulsion_maximum_supply_temperature=60,
        propulsion_recovery_temperature=50,
    )
    control.update_parameters(parameters)
    runner.update_simulation_inputs(
        drives_inputs(shorepower=SHOREPOWER_HEAT, pcs_aft=PcsMode.PROPULSION)
    )
    _, _, with_shorepower = runner.run(5)
    runner.update_simulation_inputs(drives_inputs(pcs_aft=PcsMode.PROPULSION))

    _, _, without_shorepower = runner.run(5)

    assert (
        with_shorepower.drives_heat_dump_controller.target.value
        == parameters.shorepower_maximum_supply_temperature
    )
    assert (
        with_shorepower.drives_recovery_mix_controller.target.value
        == parameters.shorepower_recovery_temperature
    )
    assert (
        without_shorepower.drives_heat_dump_controller.target.value
        == parameters.propulsion_maximum_supply_temperature
    )
    assert (
        without_shorepower.drives_recovery_mix_controller.target.value
        == parameters.propulsion_recovery_temperature
    )
