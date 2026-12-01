import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiCheckLine } from "@remixicon/vue";

/**
 * The battery totals and circuit currents are not in the specs yet (ZERO-2782), so they read from
 * THRS placeholder fields until the backend serves them.
 */
export const BATTERIES_SOURCE = getField(
  SensorComponentType.PropulsionDrive,
  "propulsionDrive",
  "placeholder",
);

export const CIRCUIT_LOADS = [
  { circuit: "dc700", source: getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder") },
  { circuit: "ac400", source: getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder") },
  { circuit: "dc350", source: getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder") },
  { circuit: "dc24", source: getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder") },
] as const;

/** The battery bank as designed: 4.8 MWh, of which the lowest 15% is kept in reserve. */
export const BATTERY_CAPACITY_MWH = 4.8;
export const BATTERY_RESERVE = 0.15;

export const BATTERY_CHARGING_BADGES = {
  charging: { variant: "constructive", icon: RiCheckLine },
  discharging: { variant: "warning", icon: undefined },
  idle: { variant: "secondary", icon: undefined },
} as const;
