import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed, type ComputedRef } from "vue";
import { SHIP_POWER } from "./ship-power.consts";
import type { RingCouplingState } from "./ship-power.types";

/**
 * How much the widget is scaled to fit a space: as large as it can be without being wider or taller
 * than the space, so it never makes the page scroll.
 */
export function getShipPowerScale(width: number, height: number): number {
  if (width <= 0 || height <= 0) return 0;
  return Math.min(width / SHIP_POWER.width, height / SHIP_POWER.height);
}

/** The state of the coupling whose `SensorValue` is around the caller: true is closed. */
export function useRingCouplingState(): ComputedRef<RingCouplingState> {
  const closed = getFieldValue<boolean>();
  return computed(() => {
    if (closed.value === true) return "closed";
    if (closed.value === false) return "open";
    return "unknown";
  });
}
