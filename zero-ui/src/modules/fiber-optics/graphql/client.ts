import { ENV } from "@env";
import { Client, fetchExchange } from "@urql/vue";

const client = new Client({
  url: ENV.VITE_MQTT_GRAPHQL_API_SERVER_URL ?? "/api/mqtt-graphql/graphql",
  exchanges: [fetchExchange],
  // zero-mqtt-graphql only accepts POST; urql would send short queries as GET.
  preferGetMethod: false,
});

export default client;
