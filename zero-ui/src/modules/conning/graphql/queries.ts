import { gql } from "@urql/vue";

/**
 * The rudder angle and the heel as the A+T processor (atpx) publishes them, in degrees, through the
 * MQTT GraphQL API. A value older than its topic's 30 s TTL comes back as null.
 */
export const ATPX_GAUGES = gql`
  query ConningGauges {
    atpx {
      processed {
        rudderAngleDeg {
          atprocessor0 {
            value
          }
        }
        heelAngleDeg {
          atprocessor0 {
            value
          }
        }
      }
    }
  }
`;
