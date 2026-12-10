import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, type EffectScope } from "vue";
import client from "../graphql/client";
import type { QueryFiberOpticsValues } from "../graphql/queries";
import { fieldValue, formatValue, useFiberOpticsValues } from "./live";

vi.mock("../graphql/client", () => ({ default: { query: vi.fn() } }));

const FIELD = "mm-rigging-load-v1-port";

const respond = (data: unknown) => ({ toPromise: () => Promise.resolve({ data }) }) as never;

const load = (value: number | null): QueryFiberOpticsValues => ({
  fiberOptics: { values: { mmRiggingLoadV1Port: value } },
});

describe("useFiberOpticsValues", () => {
  let scope: EffectScope;

  beforeEach(() => {
    scope = effectScope();
    vi.useFakeTimers();
    vi.mocked(client.query).mockReset();
  });

  afterEach(() => {
    scope.stop();
    vi.useRealTimers();
  });

  it("reads the values at once, then every 5 s", async () => {
    vi.mocked(client.query).mockReturnValue(respond(load(12)));
    const data = scope.run(useFiberOpticsValues)!;

    await vi.advanceTimersByTimeAsync(0);
    expect(fieldValue(data.value, FIELD)).toBe(12);

    vi.mocked(client.query).mockReturnValue(respond(load(13)));
    await vi.advanceTimersByTimeAsync(4999);
    expect(fieldValue(data.value, FIELD)).toBe(12);
    await vi.advanceTimersByTimeAsync(1);
    expect(fieldValue(data.value, FIELD)).toBe(13);
  });

  it("keeps the last values when a read fails", async () => {
    vi.mocked(client.query).mockReturnValue(respond(load(12)));
    const data = scope.run(useFiberOpticsValues)!;
    await vi.advanceTimersByTimeAsync(0);

    vi.mocked(client.query).mockReturnValue(respond(undefined));
    await vi.advanceTimersByTimeAsync(5000);
    expect(fieldValue(data.value, FIELD)).toBe(12);
  });

  it("skips a tick while the previous read is still running", async () => {
    let answer!: (data: unknown) => void;
    vi.mocked(client.query).mockReturnValue({
      toPromise: () => new Promise((resolve) => (answer = (data) => resolve({ data }))),
    } as never);
    const data = scope.run(useFiberOpticsValues)!;

    await vi.advanceTimersByTimeAsync(10000);
    expect(client.query).toHaveBeenCalledOnce();

    answer(load(12));
    await vi.advanceTimersByTimeAsync(0);
    expect(fieldValue(data.value, FIELD)).toBe(12);
  });
});

describe("fieldValue", () => {
  it("knows no value before the values are read, or once they expired", () => {
    expect(fieldValue(undefined, FIELD)).toBeUndefined();
    expect(fieldValue({ fiberOptics: { values: null } }, FIELD)).toBeUndefined();
    expect(fieldValue(load(null), FIELD)).toBeNull();
  });
});

describe("formatValue", () => {
  it("shows one decimal, or a dash without a value", () => {
    expect(formatValue(12.345)).toBe("12.3");
    expect(formatValue(null)).toBe("-");
    expect(formatValue(undefined)).toBe("-");
    expect(formatValue(Number.NaN)).toBe("-");
  });
});
