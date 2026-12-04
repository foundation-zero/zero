import { mqttGraphqlClient, mqttGraphqlContext } from "@/modules/thrapp/graphql/client";
import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import { useIntervalFn } from "@vueuse/core";
import { shallowRef, type ShallowRef } from "vue";
import { CONNING_DATA } from "../graphql/queries";
import type { AtpxField, QueryConningData } from "../graphql/queries.types";

/** How often the Conning display reads its data again. */
const REFRESH_INTERVAL = 1000; // ms

/**
 * Picks the value a source shows from the Conning display's data, in the unit its renderer
 * expects; undefined until the data is read, or while the value isn't sent.
 */
export type LiveValue = (data: QueryConningData | undefined) => unknown;

const liveValues = new WeakMap<ModuleField, LiveValue>();

/** Gives a placeholder source the value it shows live. In the demo it shows its demo value. */
export function withLive<Source extends ModuleField>(source: Source, live: LiveValue): Source {
  liveValues.set(source, live);
  return source;
}

export const getLiveValue = (source: ModuleField): LiveValue | undefined => liveValues.get(source);

/** An A+T processor value, in its own unit. */
export const atpxValue =
  (field: AtpxField): LiveValue =>
  (data) =>
    data?.atpx?.processed?.[field]?.atprocessor0?.value;

/**
 * The Conning display's data, read at once and then every second. A failed read keeps the last
 * data, so a dropped request doesn't blank the display; a value that stops coming in still turns
 * unknown once its topic's TTL runs out.
 */
export function useConningData(): ShallowRef<QueryConningData | undefined> {
  const data = shallowRef<QueryConningData>();
  // A tick while a read is still running is skipped, so a late answer can't replace a newer one.
  let reading = false;

  const refresh = async () => {
    if (reading) return;
    reading = true;
    const result = await mqttGraphqlClient
      .query<QueryConningData>(
        CONNING_DATA,
        {},
        { ...mqttGraphqlContext, requestPolicy: "network-only" },
      )
      .toPromise()
      .finally(() => (reading = false));
    if (result.data) data.value = result.data;
  };

  useIntervalFn(refresh, REFRESH_INTERVAL, { immediateCallback: true });

  return data;
}
