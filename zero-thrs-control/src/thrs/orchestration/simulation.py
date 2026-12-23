from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import structlog

from thrs.input_output.base import (
    CombinedValues,
    ThrsValues,
)
from thrs.orchestration.comms import SimulationChannels
from thrs.orchestration.module import ModuleClassMap
from thrs.simulation.fmu import FmuLike
from thrs.simulation.io_mapping import CombinedIoMapping, IoMapping, ThrsModelIoMapping

logger = structlog.stdlib.get_logger(__name__)


@dataclass
class SimulationResult[
    S,
    C,
    I: ThrsValues,
    O: ThrsValues,
]:
    timestamp: datetime
    sensor_values: S
    control_values: C
    simulation_outputs: O
    simulation_inputs: I
    raw: dict[str, Any]


class Simulation[
    S,
    C,
    I: ThrsValues,
    O: ThrsValues,
]:
    def __init__(
        self,
        sensor_values_clss: ModuleClassMap | type[S],
        simulation_outputs_cls: type[O],
        fmu: FmuLike,
        simulation_inputs: I,
        start_time: datetime,
        tick_duration: timedelta,
    ) -> None:
        self._start_time = start_time
        self._ticks = 0
        self._tick_duration = tick_duration
        self._simulation_inputs = simulation_inputs
        self._simulation_outputs_cls = simulation_outputs_cls
        self._fmu = fmu
        self._io_mapping: IoMapping[Any, Any, I, O] = (
            CombinedIoMapping(sensor_values_clss, simulation_outputs_cls)
            if isinstance(sensor_values_clss, dict)
            else ThrsModelIoMapping(sensor_values_clss, simulation_outputs_cls)  # pyrefly: ignore[bad-argument-type]
        )

    @property
    def tick_duration(self) -> timedelta:
        return self._tick_duration

    def time(self) -> datetime:
        return self._start_time + self._ticks * self._tick_duration

    def tick(self, control_values: C) -> SimulationResult[S, C, I, O]:
        logger.debug("Running simulation tick")
        time = self.time()

        simulation_inputs = self._simulation_inputs
        fmu_inputs = self._io_mapping.generate_inputs(control_values, simulation_inputs)
        fmu_outputs = self._fmu.tick(fmu_inputs, self._tick_duration)
        sensor_values, simulation_outputs, raw = self._io_mapping.construct_outputs(
            fmu_inputs,
            fmu_outputs,
            control_values,
            simulation_inputs,
            time + self._tick_duration,
        )

        self._ticks += 1
        return SimulationResult(
            timestamp=time,
            sensor_values=sensor_values,
            control_values=control_values,
            simulation_outputs=simulation_outputs,
            simulation_inputs=simulation_inputs,
            raw=raw,
        )

    def update_simulation_inputs(self, simulation_inputs: I) -> None:
        self._simulation_inputs = simulation_inputs


@dataclass
class SimulationDescription:
    simulation_outputs_cls: type[ThrsValues]
    fmu_getter: Callable[[], FmuLike]
    simulation_inputs: ThrsValues


class SimulationUnit[
    S: ThrsValues | CombinedValues,
    I: ThrsValues,
    O: ThrsValues,
]:
    channels: SimulationChannels[I, O]

    def __init__(
        self,
        simulation: Simulation[S, CombinedValues, I, O],
        channels: SimulationChannels[I, O],
    ) -> None:
        self._simulation = simulation
        self._channels = channels

    def sync_simulation_channels_state(self) -> CombinedValues:
        """Synchronize control values and simulation inputs."""
        self.sync_simulation_inputs()

        control_values = self._channels.get_control_values()
        if control_values is None:
            raise RuntimeError("The simulation's control values must be seeded")
        return control_values

    def execute_simulation_tick(
        self, control_values: CombinedValues
    ) -> SimulationResult[S, CombinedValues, I, O]:
        """Execute a simulation tick and send the results to the appropriate channels."""
        return self._simulation.tick(control_values)

    async def send_simulation_updates(
        self, sim_result: SimulationResult[S, CombinedValues, I, O]
    ) -> None:
        """Send device values, simulation inputs, and simulation outputs to the appropriate channels."""
        await self._channels.send_device_values(
            sim_result.sensor_values,  # pyrefly: ignore[bad-argument-type]
            sim_result.control_values,
        )
        await self._channels.send_derived_device_values(
            sim_result.simulation_inputs,
            sim_result.simulation_outputs,
            sim_result.timestamp + self.tick_duration,
        )
        await self._channels.send_simulation_inputs(sim_result.simulation_inputs)
        await self._channels.send_simulation_outputs(sim_result.simulation_outputs)

    @property
    def tick_duration(self) -> timedelta:
        return self._simulation.tick_duration

    def time(self) -> datetime:
        return self._simulation.time()

    def sync_simulation_inputs(self) -> None:
        simulation_inputs = self._channels.get_simulation_inputs()
        if simulation_inputs is not None:
            self._simulation.update_simulation_inputs(simulation_inputs)
