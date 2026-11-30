import type { LevelBarSegments } from "./level-bar.types";

const toPercentage = (ratio: number) => Math.min(Math.max(ratio, 0), 1) * 100;

/**
 * Splits a level (a ratio from 0 to 1) into the part below the reserve and the part above it.
 * A missing level leaves the bar empty.
 */
export function getLevelBarSegments(
  level: number | null | undefined,
  reserve = 0,
): LevelBarSegments {
  if (level == null) return { reserve: 0, fill: 0 };

  const total = toPercentage(level);
  const reserved = Math.min(toPercentage(reserve), total);
  return { reserve: reserved, fill: total - reserved };
}

/**
 * Places a label under the bar: it starts at its level, except at the end of the bar, where it
 * ends there instead so it stays under the bar.
 */
export function getLevelBarLabelPosition(at: number): { left: string } | { right: string } {
  return at >= 1 ? { right: "0" } : { left: `${toPercentage(at)}%` };
}
