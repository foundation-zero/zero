import { getCompassPoint } from "../compass";

/**
 * The outline of a ring's sector, clockwise from compass angle `from` to `to`, between two radii.
 */
export function getSectorPath(from: number, to: number, inner: number, outer: number): string {
  const large = to - from > 180 ? 1 : 0;
  const outerStart = getCompassPoint(from, outer);
  const outerEnd = getCompassPoint(to, outer);
  const innerEnd = getCompassPoint(to, inner);
  const innerStart = getCompassPoint(from, inner);
  return [
    `M${outerStart.x} ${outerStart.y}`,
    `A${outer} ${outer} 0 ${large} 1 ${outerEnd.x} ${outerEnd.y}`,
    `L${innerEnd.x} ${innerEnd.y}`,
    `A${inner} ${inner} 0 ${large} 0 ${innerStart.x} ${innerStart.y}`,
    "Z",
  ].join(" ");
}

/** A value kept on a scale from `-max` to `max`, so a needle never runs off it. */
export function clampToScale(value: number, max: number): number {
  return Math.min(max, Math.max(-max, value));
}
