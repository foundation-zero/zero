import { mqttGraphqlClient, mqttGraphqlContext } from "@/modules/thrapp/graphql/client";
import { useIntervalFn } from "@vueuse/core";
import { computed, shallowRef } from "vue";
import { ATPX_GAUGES } from "../graphql/queries";
import type { QueryAtpxGauges } from "../graphql/queries.types";

/** How often the rudder angle and the heel are read again. */
const REFRESH_INTERVAL = 1000; // ms

/**
 * The rudder angle and the heel, in degrees, read from the A+T processor every second. Each is
 * undefined until it is known, or when atpx stopped sending it.
 */
export function useAtpxGauges() {
  const data = shallowRef<QueryAtpxGauges>();

  const refresh = async () => {
    const result = await mqttGraphqlClient
      .query<QueryAtpxGauges>(
        ATPX_GAUGES,
        {},
        { ...mqttGraphqlContext, requestPolicy: "network-only" },
      )
      .toPromise();
    data.value = result.data;
  };

  useIntervalFn(refresh, REFRESH_INTERVAL, { immediateCallback: true });

  const processed = computed(() => data.value?.atpx?.processed);
  return {
    rudderAngle: computed(() => processed.value?.rudderAngleDeg?.atprocessor0?.value),
    heel: computed(() => processed.value?.heelAngleDeg?.atprocessor0?.value),
  };
}
