import { LEVEL_BAR_SCALES, LEVEL_BAR_SIZES } from "./level-bar.consts";

export type LevelBarScale = keyof typeof LEVEL_BAR_SCALES;
export type LevelBarSize = keyof typeof LEVEL_BAR_SIZES;

/** How much of the bar the reserve and the fill above it take, in percent. */
export type LevelBarSegments = { reserve: number; fill: number };

/** A label under the bar at a level (a ratio from 0 to 1), such as the reserve at 15%. */
export type LevelBarMark = { label: string; at: number };
