import { LOADS_CONTEXT } from "@/modules/loads/graphql/client";
import { ALL_SAILS } from "@/modules/loads/graphql/queries/sails";
import type { QuerySails } from "@/modules/loads/types/queries";
import { useQuery } from "@urql/vue";
import { computed } from "vue";
import { SAIL_SET_GROUPS } from "./sailing.consts";

/** The sail set's groups with the sails each position can carry, as the Loads API lists them. */
export function useSailSetGroups() {
  const { data } = useQuery<QuerySails>({ query: ALL_SAILS, context: LOADS_CONTEXT });

  return computed(() => {
    const sails = data.value?.sails ?? [];
    return SAIL_SET_GROUPS.map(({ group, positions }) => ({
      group,
      positions: positions.map((position) => ({
        position,
        sails: sails.filter((sail) => sail.positionId === position),
      })),
    }));
  });
}

/**
 * Whether a placeholder field's value is the one expected, such as a sail id or a station. The
 * placeholders are typed as numbers until their real sources exist.
 */
export const isValue = (value: unknown, expected: string): boolean => value === expected;
