import { SHIP_POWER } from "./ship-power.consts";
import type { ShipPowerPoint } from "./ship-power.types";

/**
 * How much the widget is scaled to fit a space: as large as it can be without being wider or taller
 * than the space, so it never makes the page scroll.
 */
export function getShipPowerScale(width: number, height: number): number {
  if (width <= 0 || height <= 0) return 0;
  return Math.min(width / SHIP_POWER.width, height / SHIP_POWER.height);
}

/** A line's points as SVG `points`. */
export const toSvgPoints = (points: readonly ShipPowerPoint[]) =>
  points.map(([x, y]) => `${x},${y}`).join(" ");
