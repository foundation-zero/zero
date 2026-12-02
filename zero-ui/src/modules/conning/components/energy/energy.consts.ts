import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiCheckLine } from "@remixicon/vue";
import { demoFrom, demoNumber, demoState, withDemo } from "../../lib/demo.utils";

/**
 * The energy values are not in the specs yet (ZERO-2782), so each value reads
 * from its own THRS placeholder field. Wiring a value means giving it a real source and passing the
 * field it shows to its `SensorValue`, since a source's default field is not that value.
 */
/**
 * The scales are in the units the THRS fields use (J, W), so the renderers that show the values
 * also show the scales.
 */
const WATTHOUR = 3600; // J

/** The battery bank as designed: 4.8 MWh, of which the lowest 15% is kept in reserve. */
export const BATTERY_CAPACITY = 4.8e6 * WATTHOUR;
export const BATTERY_RESERVE = 0.15;

/** The heat storage as designed: 80 kWh, of which the lowest 12% is kept in reserve. */
export const HEAT_STORAGE_CAPACITY = 80e3 * WATTHOUR;
export const HEAT_STORAGE_RESERVE = 0.12;

const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");
const electricalPlaceholder = () =>
  getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder");
const heatPlaceholder = () =>
  getField(SensorComponentType.HeatTransferDevice, "pcm", "placeholder");

const batteryStateOfCharge = withDemo(drivePlaceholder(), demoNumber(0.2, 0.95));

export const BATTERY_SOURCES = {
  chargingState: withDemo(drivePlaceholder(), demoState(["charging", "discharging", "idle"])),
  stateOfCharge: batteryStateOfCharge,
  energy: withDemo(
    drivePlaceholder(),
    demoFrom([batteryStateOfCharge], (soc) => soc * BATTERY_CAPACITY),
  ),
  timeToFull: withDemo(drivePlaceholder(), demoNumber(30 * 60, 14 * 3600)), // s
};

export const CIRCUIT_LOADS = [
  { circuit: "dc700", current: withDemo(electricalPlaceholder(), demoNumber(500, 1100)) },
  { circuit: "ac400", current: withDemo(electricalPlaceholder(), demoNumber(50, 150)) },
  { circuit: "dc350", current: withDemo(electricalPlaceholder(), demoNumber(20, 60)) },
  { circuit: "dc24", current: withDemo(electricalPlaceholder(), demoNumber(20, 80)) },
] as const;

export const BATTERY_CHARGING_BADGES = {
  charging: { variant: "constructive", icon: RiCheckLine },
  discharging: { variant: "warning", icon: undefined },
  idle: { variant: "secondary", icon: undefined },
} as const;

/** The scale of the power bars, as designed. */
export const POWER_MAX = 500e3; // W

/** The scale of the heat recovery bar; assumed, as the design gives none. */
export const HEAT_RECOVERY_POWER_MAX = 40e3; // W

const powerConsumption = withDemo(electricalPlaceholder(), demoNumber(-120e3, -20e3));
const powerGeneration = withDemo(electricalPlaceholder(), demoNumber(10e3, 150e3));

export const POWER_SOURCES = {
  net: withDemo(
    electricalPlaceholder(),
    demoFrom([powerGeneration, powerConsumption], (generated, consumed) => generated + consumed),
  ),
  consumption: powerConsumption,
  generation: powerGeneration,
};

export const POWER_GROUPS = [
  {
    group: "propulsion",
    scale: "generation",
    power: withDemo(drivePlaceholder(), demoNumber(-40e3, 80e3)),
  },
  {
    group: "solar",
    scale: "generation",
    power: withDemo(electricalPlaceholder(), demoNumber(0, 100e3)),
  },
  {
    group: "consumption",
    scale: "consumption",
    power: withDemo(electricalPlaceholder(), demoNumber(-120e3, -20e3)),
  },
] as const;

const heatStateOfCharge = withDemo(heatPlaceholder(), demoNumber(0.1, 1));

export const HEAT_RECOVERY_SOURCES = {
  stateOfCharge: heatStateOfCharge,
  energy: withDemo(
    heatPlaceholder(),
    demoFrom([heatStateOfCharge], (soc) => soc * HEAT_STORAGE_CAPACITY),
  ),
  power: withDemo(heatPlaceholder(), demoNumber(0, 40e3)),
};
