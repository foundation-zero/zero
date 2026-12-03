import { LEVEL_BAR_ORIENTATIONS, LEVEL_BAR_SCALES, LEVEL_BAR_SIZES } from "./level-bar.consts";

export type LevelBarScale = keyof typeof LEVEL_BAR_SCALES;
export type LevelBarSize = keyof (typeof LEVEL_BAR_SIZES)["horizontal"];
export type LevelBarOrientation = keyof typeof LEVEL_BAR_ORIENTATIONS;

/** How much of the bar the reserve and the fill above it take, in percent. */
export type LevelBarSegments = { reserve: number; fill: number };
