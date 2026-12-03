import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, type EffectScope } from "vue";
import { useAtpxGauges } from "./atpx.utils";

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: { query: vi.fn() },
  mqttGraphqlContext: {},
}));

const respond = (data: unknown) => ({ toPromise: () => Promise.resolve({ data }) }) as never;

const atpx = (rudder: number | null, heel: number | null) => ({
  atpx: {
    processed: {
      rudderAngleDeg: { atprocessor0: rudder === null ? null : { value: rudder } },
      heelAngleDeg: { atprocessor0: heel === null ? null : { value: heel } },
    },
  },
});

describe("useAtpxGauges", () => {
  let scope: EffectScope;

  beforeEach(() => {
    scope = effectScope();
    vi.useFakeTimers();
    vi.mocked(mqttGraphqlClient.query).mockReset();
  });

  afterEach(() => {
    scope.stop();
    vi.useRealTimers();
  });

  it("reads the rudder angle and the heel at once, then every second", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(-10, 12)));
    const gauges = scope.run(useAtpxGauges)!;

    await vi.advanceTimersByTimeAsync(0);
    expect(gauges.rudderAngle.value).toBe(-10);
    expect(gauges.heel.value).toBe(12);

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(5, -3)));
    await vi.advanceTimersByTimeAsync(1000);
    expect(gauges.rudderAngle.value).toBe(5);
    expect(gauges.heel.value).toBe(-3);
  });

  it("knows no value that atpx stopped sending", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(null, 4)));
    const gauges = scope.run(useAtpxGauges)!;

    await vi.advanceTimersByTimeAsync(0);
    expect(gauges.rudderAngle.value).toBeUndefined();
    expect(gauges.heel.value).toBe(4);
  });
});
