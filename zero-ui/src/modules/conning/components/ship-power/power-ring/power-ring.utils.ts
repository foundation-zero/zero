import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed, type ComputedRef } from "vue";
import type { RingCouplingState } from "./power-ring.types";

/** The state of the coupling whose `SensorValue` is around the caller: true is closed. */
export function useRingCouplingState(): ComputedRef<RingCouplingState> {
  const closed = getFieldValue<boolean>();
  return computed(() => {
    if (closed.value === true) return "closed";
    if (closed.value === false) return "open";
    return "unknown";
  });
}
