import { mqttGraphqlClient, mqttGraphqlContext } from "@/modules/thrapp/graphql/client";
import { computed, shallowRef } from "vue";
import { APPARENT_WIND } from "../graphql/queries/atpx";
import type { QueryApparentWind } from "../types/queries";

/**
 * The apparent wind angle in degrees and speed in knots, read from the A+T processor on each
 * `refresh`. Each is undefined until it is known, or when atpx stopped sending it.
 */
export function useApparentWind() {
  const data = shallowRef<QueryApparentWind>();

  // As conning's usePolled: a refresh while a read runs is skipped, so a late answer can't replace
  // a newer one, and a failed read keeps the last data, so a dropped request doesn't blank the
  // header.
  let reading = false;

  const refresh = async () => {
    if (reading) return;
    reading = true;
    const result = await mqttGraphqlClient
      .query<QueryApparentWind>(
        APPARENT_WIND,
        {},
        { ...mqttGraphqlContext, requestPolicy: "network-only" },
      )
      .toPromise()
      .finally(() => (reading = false));
    if (result.data) data.value = result.data;
  };

  const processed = computed(() => data.value?.atpx?.processed);
  return {
    awa: computed(() => processed.value?.appWindAngle?.atprocessor0?.value),
    aws: computed(() => processed.value?.appWindSpeedKts?.atprocessor0?.value),
    refresh,
  };
}
