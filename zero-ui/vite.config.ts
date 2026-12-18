import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { fileURLToPath, URL } from "node:url";
import { defineConfig, loadEnv } from "vite";

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const baseEnv = { ...process.env, ...loadEnv(mode, process.cwd()) };
  const testEnv = process.env.PLAYWRIGHT_TEST_BASE_URL ? loadEnv("test", process.cwd()) : {};
  const env = { ...baseEnv, ...testEnv };

  return {
    server: {
      proxy: {
        "/graphql": {
          target: env.VITE_GRAPHQL_SERVER,
          changeOrigin: true,
        },
        "/graphql-ws": {
          target: env.VITE_GRAPHQL_WS_SERVER,
          ws: true,
          rewrite(path) {
            return path.replace(/^\/graphql-ws/, "graphql");
          },
        },
        "/api/loads": {
          target: env.VITE_LOADS_API_SERVER,
          changeOrigin: true,
          rewrite(path) {
            return path.replace(/^\/api\/loads/, "");
          },
        },
        "/api/mqtt-graphql": {
          target: env.VITE_MQTT_GRAPHQL_API_SERVER,
          changeOrigin: true,
          rewrite(path) {
            return path.replace(/^\/api\/mqtt-graphql/, "");
          },
        },
      },
    },
    build: {
      rolldownOptions: {
        // Rolldown does not apply Vue's @__NO_SIDE_EFFECTS__ on defineComponent to calls in other
        // modules, so it kept every @remixicon/vue icon (2.7 MB), not just the imported ones.
        // This marks every defineComponent call in the build as pure, not only Vue's.
        treeshake: { manualPureFunctions: ["defineComponent"] },
      },
    },
    plugins: [vue(), tailwindcss()],
    resolve: {
      alias: {
        "@": fileURLToPath(new URL("./src", import.meta.url)),
        "@env": fileURLToPath(new URL("./src/settings/index.ts", import.meta.url)),
        "@common": fileURLToPath(new URL("./src/modules/common", import.meta.url)),
        "@tests": fileURLToPath(new URL("./tests", import.meta.url)),
        "@components": fileURLToPath(new URL("./src/components/ui", import.meta.url)),
        "@modules": fileURLToPath(new URL("./src/modules", import.meta.url)),
      },
    },
    watch: {
      ignored: ["playwright-report/**"],
    },
  };
});
