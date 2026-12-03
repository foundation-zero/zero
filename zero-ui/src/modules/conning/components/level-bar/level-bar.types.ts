import { LEVEL_BAR_ORIENTATIONS, LEVEL_BAR_SCALES, LEVEL_BAR_SIZES } from "./level-bar.consts";

export type LevelBarScale = keyof typeof LEVEL_BAR_SCALES;
export type LevelBarSize = keyof (typeof LEVEL_BAR_SIZES)["horizontal"];
export type LevelBarOrientation = keyof typeof LEVEL_BAR_ORIENTATIONS;

/**
 * What a level does, as a battery's charging state: a sheen slides over the fill towards full while
 * charging and towards empty while discharging; idle shows none.
 */
export type LevelBarFlow = "charging" | "discharging" | "idle";

/** How much of the bar the reserve and the fill above it take, in percent. */
export type LevelBarSegments = { reserve: number; fill: number };
