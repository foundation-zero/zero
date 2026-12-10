import { useIntervalFn } from "@vueuse/core";
import { shallowRef, type ShallowRef } from "vue";
import client from "../graphql/client";
import { FIBER_OPTICS_VALUES, type QueryFiberOpticsValues } from "../graphql/queries";
import { type FiberOpticsField, graphqlName } from "./consts";

/** How often the page reads the values again. */
const REFRESH_INTERVAL = 5000; // ms

/**
 * Reads the values the page shows from the MQTT GraphQL API, at once and then every 5 s. A tick
 * while a read is still running is skipped, so a late answer can't replace a newer one. A failed
 * read keeps the last data, so a dropped request doesn't blank the page. The values still turn
 * null once the adapter has sent none for the topic's TTL.
 */
export function useFiberOpticsValues(): ShallowRef<QueryFiberOpticsValues | undefined> {
  const data = shallowRef<QueryFiberOpticsValues>();
  let reading = false;

  const refresh = async () => {
    if (reading) return;
    reading = true;
    const result = await client
      .query<QueryFiberOpticsValues>(FIBER_OPTICS_VALUES, {}, { requestPolicy: "network-only" })
      .toPromise()
      .finally(() => (reading = false));
    if (result.data) data.value = result.data;
  };

  useIntervalFn(refresh, REFRESH_INTERVAL, { immediateCallback: true });

  return data;
}

/** A field's value, undefined until the values are read and null while the API has none. */
export function fieldValue(
  data: QueryFiberOpticsValues | undefined,
  field: FiberOpticsField,
): number | null | undefined {
  return data?.fiberOptics?.values?.[graphqlName(field)];
}

/** A value with one decimal, or `-` while there is none. */
export function formatValue(value: number | null | undefined): string {
  return value == null || Number.isNaN(value) ? "-" : value.toFixed(1);
}
