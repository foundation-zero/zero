import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";
import type { ShipPowerPoint } from "../ship-power.types";

/**
 * Where a battery bank's card, its connection to the ring and its line to the hull sit, and the
 * sources of its values.
 */
export interface BatteryBankPlace {
  bank: number;
  strings: number;
  side: "port" | "starboard";
  x: number;
  y: number;
  connection: { x: number; y: number };
  line: readonly ShipPowerPoint[];
  joins?: number;
  stateOfCharge: ModuleField<SensorComponentType>;
  chargingState: ModuleField<SensorComponentType>;
}
