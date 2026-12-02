import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { usePreferredReducedMotion, useTransition } from "@vueuse/core";
import { computed, ref, watch, type ComputedRef } from "vue";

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
  return useAnimatedAngle(() => {
    const value = angle() !== undefined ? angle() : fieldValue.value;
    return typeof value === "number" ? value : undefined;
  });
}

/** How long a compass part takes to turn to a new angle. */
const TURN_DURATION = 1000; // ms

/**
 * An angle that turns to each new value instead of jumping, the short way round: from 350° to 10°
 * it turns 20°, not back 340°. The first value, after none, shows at once.
 */
export function useAnimatedAngle(angle: () => number | undefined): ComputedRef<number | undefined> {
  // Unwrapped: it keeps counting past 360° so the turn never wraps the long way round.
  const target = ref<number>();
  const turning = ref(false);

  watch(
    angle,
    (next) => {
      turning.value = next !== undefined && target.value !== undefined;
      if (next === undefined) target.value = undefined;
      else if (target.value === undefined) target.value = next;
      else target.value += getAngleBetween(target.value, next);
    },
    { immediate: true },
  );

  const reducedMotion = usePreferredReducedMotion();
  const turned = useTransition(() => target.value ?? 0, {
    duration: TURN_DURATION,
    disabled: computed(() => !turning.value || reducedMotion.value === "reduce"),
  });

  return computed(() => (target.value === undefined ? undefined : turned.value));
}
