import { beforeEach, describe, expect, it, vi } from "vitest";
import { reactive } from "vue";

const route = reactive({ query: {} as Record<string, string | null> });
const env = vi.hoisted(() => ({ ENV: { VITE_DEMO_MODE: "0" } }));

vi.mock("vue-router", () => ({ useRoute: () => route }));
vi.mock("@env", () => env);

describe("useDemoMode", () => {
  beforeEach(() => {
    route.query = {};
    env.ENV.VITE_DEMO_MODE = "0";
    vi.resetModules();
  });

  it("is off without demo mode or ?demo", async () => {
    const { useDemoMode } = await import("./demo");
    expect(useDemoMode().value).toBe(false);
  });

  it("is on when the URL asks for it with ?demo", async () => {
    const { useDemoMode } = await import("./demo");
    const isDemo = useDemoMode();

    route.query = { demo: null };

    expect(isDemo.value).toBe(true);
  });

  it("is on everywhere in demo mode", async () => {
    env.ENV.VITE_DEMO_MODE = "1";
    const { DEMO_MODE, useDemoMode } = await import("./demo");

    expect(DEMO_MODE).toBe(true);
    expect(useDemoMode().value).toBe(true);
  });
});
