from typing import Annotated

from pydantic import computed_field

from thrs.control.modules.adsorption.io import (
    AdsorptionControlValues,
    AdsorptionSensorValues,
    AdsorptionSimulationInputs,
    AdsorptionSimulationOutputs,
)
from thrs.control.modules.consumers.io import (
    ConsumersControlValues,
    ConsumersSensorValues,
    ConsumersSimulationOutputs,
)
from thrs.control.modules.dc.io import (
    DcControlValues,
    DcSensorValues,
    DcSimulationInputs,
    DcSimulationOutputs,
)
from thrs.control.modules.dhw.io import (
    DhwControlValues,
    DhwSensorValues,
    DhwSimulationInputs,
    DhwSimulationOutputs,
)
from thrs.control.modules.drives.io import (
    DrivesControlValues,
    DrivesSensorValues,
    DrivesSimulationInputs,
    DrivesSimulationOutputs,
)
from thrs.control.modules.high_temperature.io import (
    HighTemperatureSimulationInputs,
    HighTemperatureSimulationOutputs,
)
from thrs.control.modules.pcm.io import (
    PcmControlValues,
    PcmSensorValues,
    PcmSimulationOutputs,
)
from thrs.control.modules.pvt.io import (
    PvtControlValues,
    PvtSensorValues,
    PvtSimulationOutputs,
)
from thrs.control.modules.thrusters.io import (
    ThrustersControlValues,
    ThrustersSensorValues,
    ThrustersSimulationOutputs,
)
from thrs.input_output.base import Stamped, ThrsValues, component_meta, computed_meta
from thrs.input_output.definitions import sensor, simulation
from thrs.input_output.definitions.system import AmcsModeStatus
from thrs.simulation.cosimulation import (
    CoSimulationMaster,
    CoSimulationParticipant,
    Coupling,
)
from thrs.simulation.fmu import Fmu
from thrs.simulation.models.fmu_paths import (
    adsorption_path,
    dc_path,
    dhw_path,
    drives_path,
    high_temperature_path,
)


class ThrsSimulationInputs(ThrsValues):
    # thrusters
    thrusters_thruster_aft: simulation.Thruster
    thrusters_thruster_fwd: simulation.Thruster
    thrusters_seawater_supply: simulation.Boundary
    thrusters_pcs: simulation.Pcs
    # pvt
    pvt_main_fwd: simulation.HeatSource
    pvt_main_aft: simulation.HeatSource
    pvt_owners: simulation.HeatSource
    pvt_seawater_supply: simulation.Boundary
    # pcm
    pcm_freshwater_supply: simulation.Boundary
    # adsorption
    adsorption_cooling_supply: simulation.TemperatureBoundary
    adsorption_seawater_supply: simulation.Boundary
    adsorption_available_hot_temperature: Annotated[
        simulation.TemperatureBoundary, component_meta(included_in_fmu=False)
    ]
    adsorption_available_cold_temperature: Annotated[
        simulation.TemperatureBoundary, component_meta(included_in_fmu=False)
    ]
    adsorption_available_seawater_temperature: Annotated[
        simulation.TemperatureBoundary, component_meta(included_in_fmu=False)
    ]
    adsorption_chiller: Annotated[
        simulation.AdsorptionChiller, component_meta(included_in_fmu=False)
    ]
    # dhw
    dhw_freshwater_supply: simulation.OverpressureTemperatureBoundary
    dhw_hvac_exchanger: simulation.HvacExchanger
    dhw_seawater_supply: simulation.TemperatureBoundary
    dhw_hotwater_demand: simulation.FlowBoundary
    dhw_heatpump: Annotated[
        simulation.HeatpumpCompressor, component_meta(included_in_fmu=False)
    ]
    # dc
    dc_brightloop_fwd1: simulation.ActiveHeatSource
    dc_brightloop_fwd2: simulation.ActiveHeatSource
    dc_brightloop_aft1: simulation.ActiveHeatSource
    dc_brightloop_aft2: simulation.ActiveHeatSource
    dc_brightloop_aft3: simulation.ActiveHeatSource
    dc_brightloop_aft4: simulation.ActiveHeatSource
    dc_ugrid1: simulation.Ugrid
    dc_ugrid2: simulation.Ugrid
    dc_seawater_supply: simulation.Boundary
    # drives
    drives_oil_cooler_aft: simulation.HeatSource
    drives_oil_cooler_fwd: simulation.HeatSource
    drives_propdrive_aft1: simulation.PropulsionDrive
    drives_propdrive_aft2: simulation.PropulsionDrive
    drives_propdrive_fwd1: simulation.PropulsionDrive
    drives_propdrive_fwd2: simulation.PropulsionDrive
    drives_shorepower: simulation.ActiveHeatSource
    drives_seawater_supply: simulation.Boundary
    drives_pcs_aft: simulation.Pcs
    drives_pcs_fwd: simulation.Pcs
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

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def cooling_temperature_adsorption_supply(self) -> sensor.TemperatureSensor:
        return sensor.TemperatureSensor(
            temperature=self.adsorption_cooling_supply.temperature
        )

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd1_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd1_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd1_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd1_converter4(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd2_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd2_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd2_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_fwd2_converter4(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_fwd2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft1_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft1_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft1_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft1_converter4(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft1)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft2_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft2_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft2_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft2)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft3_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft3)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft3_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft3)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft3_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft3)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft4_converter1(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft4)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft4_converter2(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft4)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft4_converter3(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft4)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def dc_brightloop_aft4_converter4(self) -> sensor.BrightloopConverter:
        return simulation.brightloop_converter(self.dc_brightloop_aft4)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def drives_shorepower1a(self) -> sensor.ShorePowerConverter:
        return simulation.shore_power_converter(self.drives_shorepower)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def drives_shorepower1b(self) -> sensor.ShorePowerConverter:
        return simulation.shore_power_converter(self.drives_shorepower)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def drives_shorepower2a(self) -> sensor.ShorePowerConverter:
        return simulation.shore_power_converter(self.drives_shorepower)

    @computed_field(json_schema_extra=computed_meta(included_in_fmu=False))
    @property
    def drives_shorepower2b(self) -> sensor.ShorePowerConverter:
        return simulation.shore_power_converter(self.drives_shorepower)


class ThrsSimulationOutputs(
    ThrustersSimulationOutputs,
    PvtSimulationOutputs,
    PcmSimulationOutputs,
    ConsumersSimulationOutputs,
    AdsorptionSimulationOutputs,
    DhwSimulationOutputs,
    DcSimulationOutputs,
    DrivesSimulationOutputs,
):
    pass


participants = [
    CoSimulationParticipant(
        lambda: Fmu(high_temperature_path),
        [
            ThrustersSensorValues,
            PvtSensorValues,
            PcmSensorValues,
            ConsumersSensorValues,
        ],
        [
            ThrustersControlValues,
            PvtControlValues,
            PcmControlValues,
            ConsumersControlValues,
        ],
        HighTemperatureSimulationInputs,
        HighTemperatureSimulationOutputs,
        [
            # dhw to consumers
            Coupling(
                "dhw_consumers_exchanger", "flow", "consumers_dhw_supply", "flow", 0.0
            ),
            Coupling(
                "dhw_consumers_exchanger",
                "temperature_supply",
                "consumers_dhw_supply",
                "temperature",
                30.0,
            ),
            # adsorption to consumers
            Coupling(
                "adsorption_consumers_exchanger",
                "flow",
                "consumers_adsorption_supply",
                "flow",
                0.0,
            ),
            Coupling(
                "adsorption_consumers_exchanger",
                "temperature_supply",
                "consumers_adsorption_supply",
                "temperature",
                30.0,
            ),
        ],
    ),
    CoSimulationParticipant(
        lambda: Fmu(adsorption_path),
        [AdsorptionSensorValues],
        [AdsorptionControlValues],
        AdsorptionSimulationInputs,
        AdsorptionSimulationOutputs,
        [
            # consumers to adsorption
            Coupling(
                "consumers_adsorption_exchanger",
                "flow",
                "adsorption_consumers_supply",
                "flow",
                0.0,
            ),
            Coupling(
                "consumers_adsorption_exchanger",
                "temperature_supply",
                "adsorption_consumers_supply",
                "temperature",
                30.0,
            ),
            # dhw to adsorption
            Coupling(
                "dhw_adsorption_exchanger", "flow", "adsorption_dhw_supply", "flow", 0.0
            ),
            Coupling(
                "dhw_adsorption_exchanger",
                "temperature_supply",
                "adsorption_dhw_supply",
                "temperature",
                30.0,
            ),
        ],
    ),
    CoSimulationParticipant(
        lambda: Fmu(dhw_path),
        [DhwSensorValues],
        [DhwControlValues],
        DhwSimulationInputs,
        DhwSimulationOutputs,
        [
            # consumers to dhw
            Coupling(
                "consumers_dhw_exchanger", "flow", "dhw_consumers_supply", "flow", 0.0
            ),
            Coupling(
                "consumers_dhw_exchanger",
                "temperature_supply",
                "dhw_consumers_supply",
                "temperature",
                30.0,
            ),
            # adsorption to dhw
            Coupling(
                "adsorption_dhw_exchanger", "flow", "dhw_adsorption_supply", "flow", 0.0
            ),
            Coupling(
                "adsorption_dhw_exchanger",
                "temperature_supply",
                "dhw_adsorption_supply",
                "temperature",
                30.0,
            ),
            # dc to dhw
            Coupling("dc_dhw_exchanger", "flow", "dhw_dc_supply", "flow", 0.0),
            Coupling(
                "dc_dhw_exchanger",
                "temperature_supply",
                "dhw_dc_supply",
                "temperature",
                30.0,
            ),
            # drives to dhw
            Coupling("drives_dhw_exchanger", "flow", "dhw_drives_supply", "flow", 0.0),
            Coupling(
                "drives_dhw_exchanger",
                "temperature_supply",
                "dhw_drives_supply",
                "temperature",
                30.0,
            ),
        ],
    ),
    CoSimulationParticipant(
        lambda: Fmu(dc_path),
        [DcSensorValues],
        [DcControlValues],
        DcSimulationInputs,
        DcSimulationOutputs,
        [
            # dhw to dc
            Coupling("dhw_dc_exchanger", "flow", "dc_dhw_supply", "flow", 0.0),
            Coupling(
                "dhw_dc_exchanger",
                "temperature_supply",
                "dc_dhw_supply",
                "temperature",
                30.0,
            ),
        ],
    ),
    CoSimulationParticipant(
        lambda: Fmu(drives_path),
        [DrivesSensorValues],
        [DrivesControlValues],
        DrivesSimulationInputs,
        DrivesSimulationOutputs,
        [
            # dhw to drives
            Coupling("dhw_drives_exchanger", "flow", "drives_dhw_supply", "flow", 0.0),
            Coupling(
                "dhw_drives_exchanger",
                "temperature_supply",
                "drives_dhw_supply",
                "temperature",
                30.0,
            ),
        ],
    ),
]

thrs_cosimulation = CoSimulationMaster(participants)
