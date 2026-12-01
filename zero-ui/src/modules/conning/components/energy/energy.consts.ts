import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiCheckLine } from "@remixicon/vue";

/**
 * The energy values are not in the specs yet (ZERO-2782), so each value reads
 * from its own THRS placeholder field. Wiring a value means giving it a real source and passing the
 * field it shows to its `SensorValue`, since a source's default field is not that value.
 */
const drivePlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");
const electricalPlaceholder = () =>
  getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder");
const heatPlaceholder = () =>
  getField(SensorComponentType.HeatTransferDevice, "pcm", "placeholder");

export const BATTERY_SOURCES = {
  chargingState: drivePlaceholder(),
  stateOfCharge: drivePlaceholder(),
  energy: drivePlaceholder(),
  timeToFull: drivePlaceholder(),
};

export const CIRCUIT_LOADS = [
  { circuit: "dc700", current: electricalPlaceholder() },
  { circuit: "ac400", current: electricalPlaceholder() },
  { circuit: "dc350", current: electricalPlaceholder() },
  { circuit: "dc24", current: electricalPlaceholder() },
] as const;

/**
 * The scales are in the units the THRS fields use (J, W), so the renderers that show the values
 * also show the scales.
 */
const WATTHOUR = 3600; // J

/** The battery bank as designed: 4.8 MWh, of which the lowest 15% is kept in reserve. */
export const BATTERY_CAPACITY = 4.8e6 * WATTHOUR;
export const BATTERY_RESERVE = 0.15;

export const BATTERY_CHARGING_BADGES = {
  charging: { variant: "constructive", icon: RiCheckLine },
  discharging: { variant: "warning", icon: undefined },
  idle: { variant: "secondary", icon: undefined },
} as const;

/** The scale of the power bars, as designed. */
export const POWER_MAX = 500e3; // W

export const POWER_SOURCES = {
  net: electricalPlaceholder(),
  consumption: electricalPlaceholder(),
  generation: electricalPlaceholder(),
};

export const POWER_GROUPS = [
  { group: "propulsion", scale: "generation", power: drivePlaceholder() },
  { group: "solar", scale: "generation", power: electricalPlaceholder() },
  { group: "consumption", scale: "consumption", power: electricalPlaceholder() },
] as const;

/** The heat storage as designed: 80 kWh, of which the lowest 12% is kept in reserve. */
export const HEAT_STORAGE_CAPACITY = 80e3 * WATTHOUR;
export const HEAT_STORAGE_RESERVE = 0.12;

export const HEAT_RECOVERY_SOURCES = {
  stateOfCharge: heatPlaceholder(),
  energy: heatPlaceholder(),
  power: heatPlaceholder(),
};
