from asyncio import TaskGroup
from typing import Any, NamedTuple

from thrs.input_output.base import CombinedValues, ThrsValues
from thrs.orchestration.module import Module, ModuleTick
from thrs.orchestration.simulation import SimulationResult, SimulationUnit
from thrs.persistence.manager import PersistManager
from thrs.runtime.runners.base import SnapshotRunner


class LockstepTick[S: CombinedValues, I: ThrsValues, O: ThrsValues](NamedTuple):
    simulation: SimulationResult[S, CombinedValues, I, O]
    modules: list[tuple[Module[Any, Any, Any, Any, Any], ModuleTick[Any, Any, Any]]]


class LockstepRunner[
    S: CombinedValues,
    I: ThrsValues,
    O: ThrsValues,
](SnapshotRunner):
    """Runs simulation and control in lockstep, in memory; `publish` sends the latest tick."""

    def __init__(
        self,
        control_modules: list[Module[Any, Any, Any, Any, Any]],
        simulation_module: SimulationUnit[S, I, O],
        persistence: PersistManager,
    ) -> None:
        self.control_modules = control_modules
        self.simulation_module = simulation_module
        self._persistence = persistence

        self._control_values = CombinedValues(
            values={
                module.name: module._control.manual_controls
                for module in control_modules
            }
        )
        self._unpublished: LockstepTick[S, I, O] | None = None

    async def tick(self) -> None:
        """Run simulation and control in lockstep for a tick.

        Retrieve parameters and automation modes from the control channels, and simulation inputs from the simulation channels.
        The simulation gets the control values of the previous tick. Control gets the
        simulation's sensor values, and those control values as the actuated ones.
        """
        for module in self.control_modules:
            await module.sync_control_channels_state()

        self.simulation_module.sync_simulation_inputs()

        sim_result = self.simulation_module.execute_simulation_tick(
            self._control_values
        )

        module_ticks = [
            (
                module,
                module.compute(
                    sim_result.sensor_values.values.get(module.name),
                    sim_result.control_values.values.get(module.name),
                ),
            )
            for module in self.control_modules
        ]
        for module, module_tick in module_ticks:
            await self._persistence.persist(module.name, module_tick.controller_state)

        # Automatic controls update their control values in place on every tick.
        self._control_values = CombinedValues(
            values={
                module.name: module_tick.control_values.model_copy(deep=True)
                for module, module_tick in module_ticks
            }
        )
        self._unpublished = LockstepTick(sim_result, module_ticks)

    async def publish(self) -> None:
        """Send the latest tick, if it was not sent yet."""
        unpublished = self._unpublished
        if unpublished is None:
            return

        async with TaskGroup() as tg:
            tg.create_task(
                self.simulation_module.send_simulation_updates(unpublished.simulation)
            )
            for module, module_tick in unpublished.modules:
                tg.create_task(module.send_control_updates(module_tick))

        if self._unpublished is unpublished:
            self._unpublished = None
