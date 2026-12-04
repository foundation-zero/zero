import { gql } from "@urql/vue";

/** The A+T processor's (atpx) values the Conning display shows, each under its atpx name. */
export const ATPX_FIELDS = [
  "trueWindDirDegt", // °, true north
  "trueWindAngle", // °, negative to port
  "trueWindSpeedKts",
  "appWindAngle", // °, negative to port
  "appWindSpeedKts",
  "headingDegt", // °, true north
  "gnssSogKts",
  "boatSpeedKts", // through the water
  "rudderAngleDeg",
  "heelAngleDeg",
  "waterTempDegc",
  "barometerMbar",
  "airTempDegc",
] as const;

/**
 * Everything the Conning display reads live from the MQTT GraphQL API, in one request. A value
 * older than its topic's TTL comes back as null.
 */
export const CONNING_DATA = gql`
  query ConningData {
    atpx {
      processed {
        ${ATPX_FIELDS.map((field) => `${field} { atprocessor0 { value } }`).join("\n")}
      }
    }
  }
`;
