import { isPlaceholder } from "@common/components/placeholder";
import type { MeasuredValue } from "../conning-value";
import type { LevelBarSegments } from "./level-bar.types";

const toPercentage = (ratio: number) => Math.min(Math.max(ratio, 0), 1) * 100;

/**
 * Splits a level (a ratio from 0 to 1) into the part below the reserve and the part above it.
 * A missing level, or one without a source, leaves the bar empty.
 */
export function getLevelBarSegments(level: MeasuredValue, reserve = 0): LevelBarSegments {
  if (level == null || isPlaceholder(level)) return { reserve: 0, fill: 0 };

  const total = toPercentage(level);
  const reserved = Math.min(toPercentage(reserve), total);
  return { reserve: reserved, fill: total - reserved };
}
