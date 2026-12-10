import { gql } from "@urql/vue";

export const RIGGING_LOADS = gql`
  query RiggingLoads {
    fiberOptics {
      values {
        mmRiggingLoadV1Port
        mmRiggingLoadV1Stbd
        mmRiggingLoadD1Port
        mmRiggingLoadD1Stbd
        mzRiggingLoadV1Port
        mzRiggingLoadV1Stbd
        mzRiggingLoadD1Port
        mzRiggingLoadD1Stbd
        mzRiggingLoadForestay
      }
    }
  }
`;
