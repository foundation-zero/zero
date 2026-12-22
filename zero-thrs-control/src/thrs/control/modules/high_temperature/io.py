from typing import Annotated

from pydantic import computed_field

from thrs.control.modules.consumers.io import (
    ConsumersSimulationOutputs,
)
from thrs.control.modules.pcm.io import (
    PcmSimulationOutputs,
)
from thrs.control.modules.pvt.io import (
    PvtSimulationOutputs,
)
from thrs.control.modules.thrusters.io import (
    ThrustersSimulationOutputs,
)
from thrs.input_output.base import Stamped, ThrsValues, component_meta, computed_meta
from thrs.input_output.definitions import sensor, simulation
from thrs.input_output.definitions.system import AmcsModeStatus


class HighTemperatureSimulationInputs(ThrsValues):
    thrusters_thruster_aft: simulation.HeatSource
    thrusters_thruster_fwd: simulation.HeatSource
    thrusters_seawater_supply: simulation.Boundary
    thrusters_pcs_aft: simulation.Pcs
    thrusters_pcs_fwd: simulation.Pcs
    pvt_main_fwd: simulation.HeatSource
    pvt_main_aft: simulation.HeatSource
    pvt_owners: simulation.HeatSource
    pvt_seawater_supply: simulation.Boundary
    pcm_freshwater_supply: simulation.Boundary
    consumers_dhw_supply: simulation.Boundary
    consumers_adsorption_supply: simulation.Boundary
    mode: Annotated[AmcsModeStatus, component_meta(included_in_fmu=False)]

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def freshwater_temperature_pcm_supply(self) -> sensor.TemperatureSensor:
        return sensor.TemperatureSensor(
            temperature=self.pcm_freshwater_supply.temperature
        )

    @computed_field(
        json_schema_extra=computed_meta(
            included_in_fmu=False, component_type="pyranometer"
        )
    )
    @property
    def pvt_pyranometer_ps(self) -> sensor.Pyranometer:
        return sensor.Pyranometer(irradiance=Stamped.stamp(0))

    @computed_field(
        json_schema_extra=computed_meta(
            included_in_fmu=False, component_type="pyranometer"
        )
    )
    @property
    def pvt_pyranometer_sb(self) -> sensor.Pyranometer:
        return sensor.Pyranometer(irradiance=Stamped.stamp(0))


class HighTemperatureSimulationOutputs(
    PcmSimulationOutputs,
    ConsumersSimulationOutputs,
    PvtSimulationOutputs,
    ThrustersSimulationOutputs,
):
    pass
