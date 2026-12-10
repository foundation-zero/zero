import { gql } from "@urql/vue";

/**
 * The apparent wind angle (degrees, −180…180) and speed (knots) as the A+T processor (atpx)
 * publishes them, through the MQTT GraphQL API. A value older than its topic's 30 s TTL comes back
 * as null.
 */
export const APPARENT_WIND = gql`
  query LoadsApparentWind {
    atpx {
      processed {
        appWindAngle {
          atprocessor0 {
            value
          }
        }
        appWindSpeedKts {
          atprocessor0 {
            value
          }
        }
      }
    }
  }
`;
