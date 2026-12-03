import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";

/** Where a battery bank's card and its connection to the ring sit, and the sources of its values. */
export interface BatteryBankPlace {
  bank: number;
  strings: number;
  side: "port" | "starboard";
  x: number;
  y: number;
  connection: { x: number; y: number };
  stateOfCharge: ModuleField<SensorComponentType>;
  chargingState: ModuleField<SensorComponentType>;
}
