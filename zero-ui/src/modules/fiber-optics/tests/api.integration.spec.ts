import { ENV } from "@/settings";
import { Client, fetchExchange } from "@urql/vue";
import { describe, expect, test } from "vitest";
import { FIBER_OPTICS_VALUES, type QueryFiberOpticsValues } from "../graphql/queries";

const client = new Client({
  url: `${ENV.VITE_MQTT_GRAPHQL_API_SERVER}/graphql`,
  exchanges: [fetchExchange],
  preferGetMethod: false,
});

// An unknown field fails the whole query, so this checks the API knows every field the page shows.
describe("MQTT GraphQL API", () => {
  describe("Fiber optics", () => {
    test("query does not return errors", async () => {
      const result = await client.query<QueryFiberOpticsValues>(FIBER_OPTICS_VALUES, {});

      expect(result.error).toBeUndefined();
      expect(result.data?.fiberOptics).not.toBeNull();
    });
  });
});
