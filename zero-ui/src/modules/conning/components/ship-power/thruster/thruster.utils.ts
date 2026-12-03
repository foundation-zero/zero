import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import type { ThrusterMode } from "@/modules/thrapp/types/thrs";
import { createContext } from "reka-ui";
import { computed, type ComputedRef } from "vue";
import { THRUSTER_DIAL, THRUSTER_DIAL_TONES } from "./thruster.consts";
import type { ThrusterDialTone } from "./thruster.types";

/** A field value as a thruster mode, or undefined when it isn't one. */
export function toThrusterMode(value: unknown): ThrusterMode | undefined {
  return typeof value === "string" &&
    Object.prototype.hasOwnProperty.call(THRUSTER_DIAL_TONES, value)
    ? (value as ThrusterMode)
    : undefined;
}

/** The mode of the thruster whose `SensorValue` is around the caller; unknown is undefined. */
export function useThrusterMode(): ComputedRef<ThrusterMode | undefined> {
  const value = getFieldValue<unknown>();
  return computed(() => toThrusterMode(value.value));
}

/**
 * How far a thruster's dial fills: its power, used or generated, as a share of `maxPower`. Empty
 * while the power is unknown.
 */
export function getThrusterLevel(power: unknown, maxPower: number): number {
  if (typeof power !== "number" || maxPower <= 0) return 0;
  return Math.min(Math.abs(power) / maxPower, 1);
}

/** A length in the dial's design units as a share of the dial, so HTML parts scale with it. */
export function toDialPercent(units: number): string {
  return `${(units / THRUSTER_DIAL.box) * 100}%`;
}

type ThrusterDialContext = { tone: ComputedRef<ThrusterDialTone> };

/** A dial tells its fill and pod the colours of its thruster's mode, so the mode is read once. */
export const [injectThrusterDialContext, provideThrusterDialContext] =
  createContext<ThrusterDialContext>("ThrusterDial");
