import loadsClient from "@/modules/loads/graphql/client";
import type { QueryVariableActual } from "@/modules/loads/types/queries";
import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, type EffectScope } from "vue";
import type { QueryConningData } from "../graphql/queries.types";
import { atpxValue, getLiveValue, loadsValue, useConningData, withLive } from "./live.utils";

vi.mock("@/modules/loads/graphql/client", () => ({
  default: { query: vi.fn() },
  LOADS_CONTEXT: {},
}));

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: { query: vi.fn() },
  mqttGraphqlContext: {},
}));

const respond = (data: unknown) => ({ toPromise: () => Promise.resolve({ data }) }) as never;

const atpx = (heading: number | null) =>
  ({
    atpx: {
      processed: { headingDegt: { atprocessor0: heading === null ? null : { value: heading } } },
    },
  }) as unknown as QueryConningData;

const mastLoads = (main: number | null): QueryVariableActual =>
  ({
    variables: [{ id: "main-mast-compression-load", actual: { value: main } }],
  }) as QueryVariableActual;

describe("useConningData", () => {
  let scope: EffectScope;

  beforeEach(() => {
    scope = effectScope();
    vi.useFakeTimers();
    vi.mocked(mqttGraphqlClient.query).mockReset();
    vi.mocked(loadsClient.query).mockReset().mockReturnValue(respond(undefined));
  });

  afterEach(() => {
    scope.stop();
    vi.useRealTimers();
  });

  it("reads the data at once, then every second", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(90)));
    const data = scope.run(useConningData)!;

    await vi.advanceTimersByTimeAsync(0);
    expect(atpxValue("headingDegt")(data.value)).toBe(90);

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(180)));
    await vi.advanceTimersByTimeAsync(1000);
    expect(atpxValue("headingDegt")(data.value)).toBe(180);
  });

  it("keeps the last data when a read fails", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(atpx(90)));
    const data = scope.run(useConningData)!;
    await vi.advanceTimersByTimeAsync(0);

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(undefined));
    await vi.advanceTimersByTimeAsync(1000);
    expect(atpxValue("headingDegt")(data.value)).toBe(90);
  });

  it("skips a tick while the previous read is still running", async () => {
    let answer!: (data: unknown) => void;
    vi.mocked(mqttGraphqlClient.query).mockReturnValue({
      toPromise: () => new Promise((resolve) => (answer = (data) => resolve({ data }))),
    } as never);
    const data = scope.run(useConningData)!;

    await vi.advanceTimersByTimeAsync(2000);
    expect(mqttGraphqlClient.query).toHaveBeenCalledOnce();

    answer(atpx(90));
    await vi.advanceTimersByTimeAsync(0);
    expect(atpxValue("headingDegt")(data.value)).toBe(90);
  });
});

describe("useConningData with the Loads API", () => {
  let scope: EffectScope;

  beforeEach(() => {
    scope = effectScope();
    vi.useFakeTimers();
    vi.mocked(mqttGraphqlClient.query)
      .mockReset()
      .mockReturnValue(respond(atpx(90)));
    vi.mocked(loadsClient.query).mockReset();
  });

  afterEach(() => {
    scope.stop();
    vi.useRealTimers();
  });

  it("reads the mast base loads next to the MQTT data", async () => {
    vi.mocked(loadsClient.query).mockReturnValue(respond(mastLoads(82)));
    const data = scope.run(useConningData)!;

    await vi.advanceTimersByTimeAsync(0);
    expect(atpxValue("headingDegt")(data.value)).toBe(90);
    expect(loadsValue("main-mast-compression-load")(data.value)).toBe(82);
    expect(loadsValue("mizzen-mast-compression-load")(data.value)).toBeUndefined();
  });

  it("shows the MQTT data while the Loads API hasn't answered yet", async () => {
    vi.mocked(loadsClient.query).mockReturnValue({
      toPromise: () => new Promise(() => {}),
    } as never);
    const data = scope.run(useConningData)!;

    await vi.advanceTimersByTimeAsync(3000);
    expect(atpxValue("headingDegt")(data.value)).toBe(90);
    expect(mqttGraphqlClient.query).toHaveBeenCalledTimes(4);
    expect(loadsClient.query).toHaveBeenCalledOnce();
  });
});

describe("loadsValue", () => {
  it("knows no value the Loads API has none for", () => {
    expect(loadsValue("main-mast-compression-load")(mastLoads(null))).toBeUndefined();
  });
});

describe("atpxValue", () => {
  it("knows no value before the data is read, or that atpx stopped sending", () => {
    expect(atpxValue("headingDegt")(undefined)).toBeUndefined();
    expect(atpxValue("headingDegt")(atpx(null))).toBeUndefined();
  });
});

describe("withLive", () => {
  it("gives a source its live value, and no other source", () => {
    const live = atpxValue("headingDegt");
    const source = withLive(getField(SensorComponentType.Pcs, "thrusters", "placeholder"), live);

    expect(getLiveValue(source)).toBe(live);
    expect(
      getLiveValue(getField(SensorComponentType.Pcs, "thrusters", "placeholder")),
    ).toBeUndefined();
  });
});
