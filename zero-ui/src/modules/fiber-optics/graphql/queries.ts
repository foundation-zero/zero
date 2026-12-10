import { gql } from "@urql/vue";
import { FIBER_OPTICS_FIELDS, graphqlName } from "../lib/consts";

/** The fields the page shows, by their GraphQL name; null once the adapter sent none for 30 s. */
export type QueryFiberOpticsValues = {
  fiberOptics: { values: Record<string, number | null> | null } | null;
};

export const FIBER_OPTICS_VALUES = gql`
  query FiberOpticsValues {
    fiberOptics {
      values {
        ${FIBER_OPTICS_FIELDS.map(graphqlName).join("\n        ")}
      }
    }
  }
`;
