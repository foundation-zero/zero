import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import type { ThrusterMode } from "@/modules/thrapp/types/thrs";
import { createContext } from "reka-ui";
import { computed, type ComputedRef, type Ref } from "vue";
import { PROPELLER_HALF_TURNS, THRUSTER_DIAL, THRUSTER_DIAL_TONES } from "./thruster.consts";
import type { ThrusterDialTone, ThrusterInverterState } from "./thruster.types";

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

/**
 * How long a thruster's propeller takes for half a turn at a `level` of its power, in seconds: the
 * more power, the faster, in steps so a running animation only changes speed now and then. None
 * while the thruster has no power.
 */
export function getPropellerHalfTurn(level: number): number | undefined {
  if (level <= 0) return undefined;
  const step = Math.min(
    Math.floor(level * PROPELLER_HALF_TURNS.length),
    PROPELLER_HALF_TURNS.length - 1,
  );
  return PROPELLER_HALF_TURNS[step];
}

type ThrusterDialContext = { tone: ComputedRef<ThrusterDialTone>; maxPower: Ref<number> };

/**
 * A dial tells its fill and pod the colours of its thruster's mode and the most power it can
 * reach, so both are set once, on the dial.
 */
export const [injectThrusterDialContext, provideThrusterDialContext] =
  createContext<ThrusterDialContext>("ThrusterDial");

/** Whether the inverter whose `SensorValue` is around the caller runs. */
export function useThrusterInverterState(): ComputedRef<ThrusterInverterState> {
  const active = getFieldValue<unknown>();
  return computed(() => {
    if (typeof active.value !== "boolean") return "unknown";
    return active.value ? "active" : "idle";
  });
}
