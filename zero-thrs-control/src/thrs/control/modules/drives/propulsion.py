from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from statemachine import State, StateChart

from thrs.control.modules.drives.state import PropulsionControlMode
from thrs.input_output.base import Stamped
from thrs.input_output.definitions import control, sensor
from thrs.input_output.definitions.units import DeltaT, PcsMode

# Sailing keeps the valves open without cooling; if the pod turns out not to need
# that, treat it as off.
_STANDBY_PCS_MODES = {PcsMode.SAILING.value}
_RUNNING_PCS_MODES = {
    PcsMode.PROPULSION.value,
    PcsMode.MANEUVERING.value,
    PcsMode.REGENERATION.value,
}


@dataclass(frozen=True)
class PropulsionSideSensors:
    """What one pod's PCS and its two drives' cooling report."""

    pcs: sensor.Pcs
    temperature_supply: sensor.TemperatureSensor
    temperature_returns: Sequence[sensor.TemperatureSensor]


class _PropulsionSide:
    """One pod's two drives: their switch valves, and whether they need flow."""

    def __init__(
        self,
        switches: Sequence[control.Valve],
        cooldown_temperature_difference: Callable[[], DeltaT],
        time_fn: Callable[[], datetime],
    ) -> None:
        self._switches = switches
        self._cooldown_temperature_difference = cooldown_temperature_difference
        self._time = time_fn
        self.running = False
        self.on = False
        self.needs_flow = False

    def update(self, sensors: PropulsionSideSensors) -> None:
        """A side needs flow while its pod runs, and after it stops for as long as
        its drives are still warm."""
        mode = sensors.pcs.mode.value
        self.running = mode in _RUNNING_PCS_MODES
        self.on = self.running or mode in _STANDBY_PCS_MODES
        self.needs_flow = self.running or (self.needs_flow and self._warm(sensors))

        valve_setpoint = (
            control.Valve.OPEN if self.on or self.needs_flow else control.Valve.CLOSED
        )
        for switch in self._switches:
            switch.setpoint = Stamped(value=valve_setpoint, timestamp=self._time())

    def _warm(self, sensors: PropulsionSideSensors) -> bool:
        supply = sensors.temperature_supply.temperature.value
        return any(
            temperature_return.temperature.value - supply
            >= self._cooldown_temperature_difference()
            for temperature_return in sensors.temperature_returns
        )


class _PropulsionStateMachine(StateChart["PropulsionControl"]):
    """Each event takes the first of its transitions whose condition holds."""

    # An error in a guard or action raises instead of becoming an unhandled event.
    catch_errors_as_events = False

    idle = State(initial=True)
    standby = State()
    recovery = State()
    cooldown = State()

    check_pods = (
        recovery.from_(idle, standby, cooldown, cond="_any_running")
        | cooldown.from_(recovery, cond="not _any_running and _any_needs_flow")
        | standby.from_(
            idle, recovery, cooldown, cond="not _any_needs_flow and _any_on"
        )
        | idle.from_(
            standby, recovery, cooldown, cond="not _any_needs_flow and not _any_on"
        )
    )


class PropulsionControl:
    """The cooling of the propulsion drives of both pods, which share one pump.

    Each pod's switch valves are open while the pod is on or its drives are still
    warm after it stopped; the mode follows the pods together.
    """

    def __init__(
        self,
        switches_per_side: Sequence[Sequence[control.Valve]],
        cooldown_temperature_difference: Callable[[], DeltaT],
        time_fn: Callable[[], datetime],
    ) -> None:
        self._sides = [
            _PropulsionSide(switches, cooldown_temperature_difference, time_fn)
            for switches in switches_per_side
        ]

        self._state: str = _PropulsionStateMachine.idle.value
        self._state_machine = _PropulsionStateMachine(model=self, state_field="_state")

    @property
    def mode(self) -> PropulsionControlMode:
        return PropulsionControlMode(mode=self._state)

    @property
    def sides_needing_flow(self) -> list[bool]:
        return [side.needs_flow for side in self._sides]

    def check(self, sensors_per_side: Sequence[PropulsionSideSensors]) -> None:
        for side, sensors in zip(self._sides, sensors_per_side, strict=True):
            side.update(sensors)
        self._state_machine.check_pods()

    def _any_running(self) -> bool:
        return any(side.running for side in self._sides)

    def _any_on(self) -> bool:
        return any(side.on for side in self._sides)

    def _any_needs_flow(self) -> bool:
        return any(side.needs_flow for side in self._sides)
