import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiCheckLine } from "@remixicon/vue";

/**
 * The battery totals and circuit currents are not in the specs yet (ZERO-2782), so each value reads
 * from its own THRS placeholder field. Wiring a value means giving it a real source and passing the
 * field it shows to its `SensorValue`, since a source's default field is not that value.
 */
const batteryPlaceholder = () =>
  getField(SensorComponentType.PropulsionDrive, "propulsionDrive", "placeholder");
const circuitPlaceholder = () =>
  getField(SensorComponentType.Ugrid, "dcAcConverter", "placeholder");

export const BATTERY_SOURCES = {
  chargingState: batteryPlaceholder(),
  stateOfCharge: batteryPlaceholder(),
  energy: batteryPlaceholder(),
  timeToFull: batteryPlaceholder(),
};

export const CIRCUIT_LOADS = [
  { circuit: "dc700", current: circuitPlaceholder() },
  { circuit: "ac400", current: circuitPlaceholder() },
  { circuit: "dc350", current: circuitPlaceholder() },
  { circuit: "dc24", current: circuitPlaceholder() },
] as const;

/** The battery bank as designed: 4.8 MWh, of which the lowest 15% is kept in reserve. */
export const BATTERY_CAPACITY_MWH = 4.8;
export const BATTERY_RESERVE = 0.15;

export const BATTERY_CHARGING_BADGES = {
  charging: { variant: "constructive", icon: RiCheckLine },
  discharging: { variant: "warning", icon: undefined },
  idle: { variant: "secondary", icon: undefined },
} as const;
