import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { SensorComponentType } from "@/modules/thrapp/types/thrs";

/** A point in the widget's drawing, in the design's units. */
export type SolarPoint = readonly [x: number, y: number];

/**
 * A bimini seen from above, its top left corner at `x`, `y`: its outline, its `width`, how its
 * panels' pattern lies on it, and the solar arrays on it.
 */
export interface SolarBiminiPlace {
  bimini: "owners" | "main";
  x: number;
  y: number;
  width: number;
  path: string;
  panels: string;
  arrays: readonly SolarArrayPlace[];
}

/**
 * A solar array: its converter's icon at the bottom, with the stub up to the ring and the dashed
 * line on from there to its bimini, its name above the chip with its power, the part of its bimini it covers
 * (all of it without a `part`), the most power it gives, and the source of its power.
 */
export interface SolarArrayPlace {
  array: "owners" | "aft" | "fwd";
  part?: { y: number; height: number };
  peakPower: number;
  icon: { x: number; y: number };
  stub: { x: number; from: number; to: number };
  line: readonly SolarPoint[];
  label: { x: number; y: number };
  chip: { x: number; y: number };
  power: ModuleField<SensorComponentType>;
}
