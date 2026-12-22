import { defineStore } from "pinia";

import { DocumentInput, TypedDocumentNode } from "@urql/vue";
import { useIntervalFn, useLocalStorage } from "@vueuse/core";
import { ref, shallowRef, watch } from "vue";
import { mqttGraphqlClient, mqttGraphqlContext } from "../graphql/client";
import { MqttGraphqlModules } from "../lib/consts.types";
import { toThrsModules } from "../lib/mqtt-graphql.utils";

export const useThrsHistory = defineStore("thrsHistory", () => {
  const lastUpdate = useLocalStorage<number | null>("thrs-history-last-update", null);
  const data = ref<{ modules: MqttGraphqlModules }>();

  /** Query of the active view (see `queries.consts.ts`); nothing is queried without one. */
  const activeQuery = shallowRef<TypedDocumentNode>();

  // Responses to a request made before the active query changed are dropped.
  let latestRequest = 0;

  const refresh = async () => {
    if (!activeQuery.value) return data.value;

    const request = ++latestRequest;
    const result = await mqttGraphqlClient
      .query(
        activeQuery.value,
        {},
        {
          ...mqttGraphqlContext,
          requestPolicy: "network-only",
        },
      )
      .toPromise();

    if (request === latestRequest) {
      data.value = result.data ? { modules: toThrsModules(result.data) } : undefined;
      lastUpdate.value = Date.now();
    }
    return data.value;
  };

  const { pause, resume } = useIntervalFn(refresh, 5000);

  // The data of another view's query lacks what this view shows, so drop it before refreshing.
  // Pending responses are dropped too, also when the query is cleared.
  watch(activeQuery, () => {
    latestRequest++;
    data.value = undefined;
    void refresh();
  });

  const mutate = (query: DocumentInput, variables: Record<string, unknown>) => {
    return mqttGraphqlClient.mutation(query, variables, mqttGraphqlContext).toPromise();
  };

  return {
    data,
    lastUpdate,
    activeQuery,
    refresh,
    pause,
    resume,
    mutate,
  };
});
