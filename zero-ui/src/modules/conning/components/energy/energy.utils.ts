import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed, type ComputedRef } from "vue";
import { BATTERY_CHARGING_BADGES } from "./energy.consts";
import type { BatteryChargingState } from "./energy.types";

/**
 * A field value as a battery's charging state, or undefined when it isn't one. The placeholders are
 * typed as numbers until their real sources exist.
 */
export function toChargingState(value: unknown): BatteryChargingState | undefined {
  return typeof value === "string" &&
    Object.prototype.hasOwnProperty.call(BATTERY_CHARGING_BADGES, value)
    ? (value as BatteryChargingState)
    : undefined;
}

/** Whether the battery whose `SensorValue` is around the caller charges; unknown is undefined. */
export function useBatteryChargingState(): ComputedRef<BatteryChargingState | undefined> {
  const value = getFieldValue<unknown>();
  return computed(() => toChargingState(value.value));
}
