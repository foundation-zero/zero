import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed, type ComputedRef } from "vue";

/**
 * A point at a compass angle (degrees, clockwise from north) and a distance from the centre, in
 * SVG coordinates, where y grows downwards.
 */
export function getCompassPoint(angle: number, radius: number): { x: number; y: number } {
  const radians = (angle * Math.PI) / 180;
  return { x: radius * Math.sin(radians), y: -radius * Math.cos(radians) };
}

/**
 * The shortest turn from one compass angle to another, from -180° to 180°: negative is
 * anticlockwise (to port, when `from` is the heading).
 */
export function getAngleBetween(from: number, to: number): number {
  const turn = ((((to - from) % 360) + 540) % 360) - 180;
  return turn === -180 ? 180 : turn;
}

/**
 * The compass angle a part shows: its own prop, or else, like the THRS field renderers, the value
 * of the `SensorValue` around it. A placeholder source, or no value, gives no angle.
 */
export function useCompassAngle(
  angle: () => number | null | undefined,
): ComputedRef<number | undefined> {
  const fieldValue = getFieldValue<number>();
  return computed(() => {
    const value = angle() !== undefined ? angle() : fieldValue.value;
    return typeof value === "number" ? value : undefined;
  });
}
