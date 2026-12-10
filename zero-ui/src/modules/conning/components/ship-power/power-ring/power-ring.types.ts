import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";

/**
 * Where a ring coupling sits, its top left corner at `x`, `y`, which way it lies, and the source of
 * its state.
 */
export interface RingCouplingPlace {
  coupling: string;
  x: number;
  y: number;
  orientation: "vertical" | "horizontal";
  source: ModuleField<SensorComponentType>;
}

/** What a coupling shows: closed or open, or unknown without a value. */
export type RingCouplingState = "closed" | "open" | "unknown";
