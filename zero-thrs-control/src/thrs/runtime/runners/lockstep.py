from typing import Any

from thrs.input_output.base import CombinedValues, ThrsValues
from thrs.orchestration.module import Module
from thrs.orchestration.simulation import SimulationUnit
from thrs.persistence.manager import PersistManager
from thrs.runtime.runners.base import Runner


class LockstepRunner[
    S: CombinedValues,
    I: ThrsValues,
    O: ThrsValues,
](Runner):
    """Runs a module for a tick."""

    def __init__(
        self,
        control_modules: list[Module[Any, Any, Any, Any, Any]],
        simulation_module: SimulationUnit[S, CombinedValues, I, O],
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

    async def tick(self) -> None:
        """Run simulation and control in lockstep for a tick.
        Retrieve parameters and automation modes from the control channels, and simulation inputs from the simulation channels.
        Send control values to the simulation channels, and sensor values to the control channels.
        """
        # We are ignoring the sensor values here since we get them from the simulation result
        for module in self.control_modules:
            await module.sync_control_channels_state()

        self.simulation_module.sync_simulation_inputs()

        sim_result = self.simulation_module.execute_simulation_tick(
            self._control_values
        )

        await self.simulation_module.send_simulation_updates(sim_result)

        control_values_map = {}
        for module in self.control_modules:
            control_values, controller_state = await module.tick(
                sim_result.sensor_values.values.get(module.name)
            )
            control_values_map[module.name] = control_values
            await self._persistence.persist(module.name, controller_state)

        self._control_values = CombinedValues(values=control_values_map)
