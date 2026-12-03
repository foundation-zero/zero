import { SHIP_POWER } from "./ship-power.consts";

/**
 * How much the widget is scaled to fit a space: as large as it can be without being wider or taller
 * than the space, so it never makes the page scroll.
 */
export function getShipPowerScale(width: number, height: number): number {
  if (width <= 0 || height <= 0) return 0;
  return Math.min(width / SHIP_POWER.width, height / SHIP_POWER.height);
}

/** Where the stripes of a pattern tile run: one every `gap`, the first a unit in from the top. */
export function getStripeRows(height: number, gap: number): number[] {
  return Array.from({ length: height / gap }, (_, row) => 1 + row * gap);
}
