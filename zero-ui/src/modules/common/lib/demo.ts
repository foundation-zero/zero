import { ENV } from "@env";
import { computed } from "vue";
import { useRoute } from "vue-router";

/** Demo mode for the whole app, switched on per environment with `VITE_DEMO_MODE=1`. */
export const DEMO_MODE = ENV?.VITE_DEMO_MODE === "1";

/** Whether a page shows demo values: in demo mode, or when its URL asks for them with `?demo`. */
export function useDemoMode() {
  const route = useRoute();
  return computed(() => DEMO_MODE || "demo" in route.query);
}
