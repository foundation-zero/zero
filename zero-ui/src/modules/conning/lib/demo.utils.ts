import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import {
  useRandomizedState,
  useRandomizedValue,
} from "@/modules/thrapp/mimics/providers/mock-helpers";
import { computed, type Ref } from "vue";

/** The demo value of another source, so one demo value can follow from others. */
export type DemoValueOf = (source: ModuleField) => Ref<unknown> | undefined;

/** Makes the value a source shows in the demo; it runs in a component, so it may start a timer. */
export type DemoValue = (demoValueOf: DemoValueOf) => Ref<unknown>;

const demoValues = new WeakMap<ModuleField, DemoValue>();

/**
 * Gives a placeholder source the value the demo (`/conning?demo`) shows for it, in the unit its
 * renderer expects. Outside the demo, the source stays a placeholder.
 */
export function withDemo<Source extends ModuleField>(source: Source, demo: DemoValue): Source {
  demoValues.set(source, demo);
  return source;
}

export const getDemoValue = (source: ModuleField): DemoValue | undefined => demoValues.get(source);

/** A number between `min` and `max` that changes every 10 seconds. */
export const demoNumber =
  (min: number, max: number): DemoValue =>
  () =>
    useRandomizedValue(() => min + Math.random() * (max - min));

/** One of `states` that changes every 10 seconds. */
export const demoState =
  <T>(states: readonly T[]): DemoValue =>
  () =>
    useRandomizedState([...states]);

/**
 * A value worked out from other sources' demo values, so they agree: the stored energy from the
 * state of charge, the net power from what is generated and consumed.
 */
export const demoFrom =
  (sources: readonly ModuleField[], combine: (...values: number[]) => number): DemoValue =>
  (demoValueOf) =>
    computed(() => {
      const values = sources.map((source) => demoValueOf(source)?.value);
      return values.every((value) => typeof value === "number")
        ? combine(...(values as number[]))
        : undefined;
    });
