import loadsClient, { LOADS_CONTEXT } from "@/modules/loads/graphql/client";
import { VARIABLE_ACTUALS } from "@/modules/loads/graphql/queries/variables";
import type { QueryVariableActual } from "@/modules/loads/types/queries";
import { mqttGraphqlClient, mqttGraphqlContext } from "@/modules/thrapp/graphql/client";
import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import type { OperationResult } from "@urql/vue";
import { useIntervalFn } from "@vueuse/core";
import { computed, shallowRef, type ComputedRef } from "vue";
import { CONNING_DATA, MAST_LOAD_VARIABLES } from "../graphql/queries";
import type { AtpxField, ConningData, QueryConningData } from "../graphql/queries.types";

/** How often the Conning display reads its data again. */
const REFRESH_INTERVAL = 1000; // ms

/**
 * Picks the value a source shows from the Conning display's data, in the unit its renderer
 * expects; undefined until the data is read, or while the value isn't sent.
 */
export type LiveValue = (data: ConningData | undefined) => unknown;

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
 * Reads at once and then every second. A tick while a read is still running is skipped, so a late
 * answer can't replace a newer one. A failed read keeps the last data, so a dropped request doesn't
 * blank the display.
 */
function usePolled<Data>(read: () => Promise<OperationResult<Data>>) {
  const data = shallowRef<Data>();
  let reading = false;

  const refresh = async () => {
    if (reading) return;
    reading = true;
    const result = await read().finally(() => (reading = false));
    if (result.data) data.value = result.data;
  };

  useIntervalFn(refresh, REFRESH_INTERVAL, { immediateCallback: true });

  return data;
}

/**
 * The Conning display's data: one request to the MQTT GraphQL API, and one to the Loads API for the
 * mast base loads. A value that stops coming in still turns unknown once its topic's TTL runs out.
 */
export function useConningData(): ComputedRef<ConningData | undefined> {
  const mqtt = usePolled(() =>
    mqttGraphqlClient
      .query<QueryConningData>(
        CONNING_DATA,
        {},
        { ...mqttGraphqlContext, requestPolicy: "network-only" },
      )
      .toPromise(),
  );
  const loads = usePolled(() =>
    loadsClient
      .query<QueryVariableActual>(
        VARIABLE_ACTUALS,
        { variables: Object.values(MAST_LOAD_VARIABLES) },
        { ...LOADS_CONTEXT, requestPolicy: "network-only" },
      )
      .toPromise(),
  );

  return computed(() =>
    mqtt.value || loads.value ? { ...mqtt.value, ...loads.value } : undefined,
  );
}

/** A Loads API variable's actual value, in its own unit. */
export const loadsValue =
  (variable: string): LiveValue =>
  (data) =>
    data?.variables?.find(({ id }) => id === variable)?.actual?.value ?? undefined;
