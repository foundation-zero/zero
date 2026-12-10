import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { effectScope, type EffectScope } from "vue";
import type { QueryRiggingLoads } from "../types/queries";
import { DASHBOARDS } from "./consts.dashboards";
import { isRiggingLoad, useRiggingLoads } from "./fiber-optics.utils";

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: { query: vi.fn() },
  mqttGraphqlContext: {},
}));

const respond = (data: unknown) => ({ toPromise: () => Promise.resolve({ data }) }) as never;

const load = (value: number | null) =>
  ({ fiberOptics: { values: { mmRiggingLoadV1Port: value } } }) as QueryRiggingLoads;

describe("RIGGING_LOAD_FIELDS", () => {
  it("holds every fiber optics variable the dashboards show", () => {
    const shown = DASHBOARDS.flatMap((dashboard) =>
      dashboard.groups.flatMap((group) => group.variables.map(([id]) => id)),
    ).filter((id) => id.startsWith("fiber-optic-"));

    expect(shown.filter((id) => !isRiggingLoad(id))).toEqual([]);
  });
});

describe("useRiggingLoads", () => {
  let scope: EffectScope;

  beforeEach(() => {
    scope = effectScope();
    vi.mocked(mqttGraphqlClient.query).mockReset();
  });

  afterEach(() => scope.stop());

  it("gives a rigging load's actual once it is read", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(load(12)));
    const { actualOf, refresh } = scope.run(useRiggingLoads)!;
    expect(actualOf("fiber-optic-main-v1-ps")).toBeUndefined();

    await refresh();

    expect(actualOf("fiber-optic-main-v1-ps")).toEqual({ id: "fiber-optic-main-v1-ps", value: 12 });
  });

  it("gives no actual while the adapter sends none", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(load(null)));
    const { actualOf, refresh } = scope.run(useRiggingLoads)!;

    await refresh();

    expect(actualOf("fiber-optic-main-v1-ps")).toBeUndefined();
  });

  it("keeps the last actual when a read fails", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(load(12)));
    const { actualOf, refresh } = scope.run(useRiggingLoads)!;
    await refresh();

    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(undefined));
    await refresh();

    expect(actualOf("fiber-optic-main-v1-ps")?.value).toBe(12);
  });

  it("skips a refresh while a read runs", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue(respond(load(12)));
    const { refresh } = scope.run(useRiggingLoads)!;

    await Promise.all([refresh(), refresh()]);

    expect(vi.mocked(mqttGraphqlClient.query).mock.calls).toHaveLength(1);
  });
});
