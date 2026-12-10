import { mqttGraphqlClient, mqttGraphqlContext } from "@/modules/thrapp/graphql/client";
import { shallowRef } from "vue";
import { RIGGING_LOADS } from "../graphql/queries/fiber-optics";
import type { VariableActual } from "../types";
import type { QueryRiggingLoads } from "../types/queries";
import type { VARIABLE_IDS } from "./consts.variables";

/** The loads variables fiber optics measures, by their field in the MQTT GraphQL API. */
export const RIGGING_LOAD_FIELDS = {
  "fiber-optic-main-v1-ps": "mmRiggingLoadV1Port",
  "fiber-optic-main-v1-sb": "mmRiggingLoadV1Stbd",
  "fiber-optic-main-d1-ps": "mmRiggingLoadD1Port",
  "fiber-optic-main-d1-sb": "mmRiggingLoadD1Stbd",
  "fiber-optic-mizzen-v1-ps": "mzRiggingLoadV1Port",
  "fiber-optic-mizzen-v1-sb": "mzRiggingLoadV1Stbd",
  "fiber-optic-mizzen-d1-ps": "mzRiggingLoadD1Port",
  "fiber-optic-mizzen-d1-sb": "mzRiggingLoadD1Stbd",
  "fiber-optic-mizzen-forestay": "mzRiggingLoadForestay",
} as const satisfies Partial<Record<(typeof VARIABLE_IDS)[number], string>>;

export type RiggingLoadId = keyof typeof RIGGING_LOAD_FIELDS;
export type RiggingLoadField = (typeof RIGGING_LOAD_FIELDS)[RiggingLoadId];

export const isRiggingLoad = (id: string): id is RiggingLoadId => id in RIGGING_LOAD_FIELDS;

/** The rigging loads, read from the fiber optics adapter on each `refresh`. */
export function useRiggingLoads() {
  const data = shallowRef<QueryRiggingLoads>();

  // As conning's usePolled: a refresh while a read runs is skipped, so a late answer can't replace
  // a newer one, and a failed read keeps the last data, so a dropped request doesn't blank the
  // gauges.
  let reading = false;

  const refresh = async () => {
    if (reading) return;
    reading = true;
    const result = await mqttGraphqlClient
      .query<QueryRiggingLoads>(
        RIGGING_LOADS,
        {},
        { ...mqttGraphqlContext, requestPolicy: "network-only" },
      )
      .toPromise()
      .finally(() => (reading = false));
    if (result.data) data.value = result.data;
  };

  /** A rigging load's actual, undefined until it is read or while the adapter sends none. */
  const actualOf = (id: RiggingLoadId): VariableActual | undefined => {
    const value = data.value?.fiberOptics?.values?.[RIGGING_LOAD_FIELDS[id]];
    return value == null ? undefined : { id, value };
  };

  return { actualOf, refresh };
}
