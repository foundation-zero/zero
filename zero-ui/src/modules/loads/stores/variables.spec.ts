import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import { createTestingPinia } from "@pinia/testing";
import { createUseQueryFake } from "@tests/lib/urql";
import { useQuery } from "@urql/vue";
import { setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { APPARENT_WIND } from "../graphql/queries/atpx";
import { RIGGING_LOADS } from "../graphql/queries/fiber-optics";
import { VARIABLE_ACTUALS, VARIABLE_DEFINITIONS } from "../graphql/queries/variables";
import { DASHBOARDS, DashboardType, OVERVIEW } from "../lib/consts.dashboards";
import { SailId } from "../lib/consts.sails";
import { AWA, PositionId, SailSelection } from "../types";
import { QueryVariableActual, QueryVariableDefinition } from "../types/queries";
import { useVariablesStore } from "./variables";

vi.mock(import("@urql/vue"), async (importOriginal) => ({
  ...(await importOriginal()),
  useQuery: vi.fn(),
}));

vi.mock("@/modules/thrapp/graphql/client", () => ({
  mqttGraphqlClient: { query: vi.fn() },
  mqttGraphqlContext: {},
}));

const queries = createUseQueryFake();

const respondWithWind = (awa: number | null, aws: number | null) =>
  vi.mocked(mqttGraphqlClient.query).mockReturnValue({
    toPromise: () =>
      Promise.resolve({
        data: {
          atpx: {
            processed: {
              appWindAngle: { atprocessor0: awa === null ? null : { value: awa } },
              appWindSpeedKts: { atprocessor0: aws === null ? null : { value: aws } },
            },
          },
        },
      }),
  } as never);

const mqttGraphqlCalls = (query: unknown) =>
  vi.mocked(mqttGraphqlClient.query).mock.calls.filter(([sent]) => sent === query).length;

const sailSelection = (selection: Partial<SailSelection>): SailSelection => ({
  [PositionId.Main]: null,
  [PositionId.ForeInner]: null,
  [PositionId.ForeOuter]: null,
  [PositionId.Mizzen]: null,
  [PositionId.MizzenFore]: null,
  ...selection,
});

describe("loads variables store", () => {
  beforeEach(() => {
    localStorage.clear();
    queries.reset();
    vi.mocked(useQuery).mockImplementation(queries.useQuery);
    vi.mocked(mqttGraphqlClient.query).mockReset();
    vi.useFakeTimers();
    setActivePinia(createTestingPinia({ stubActions: false }));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("falls back to the overview when the stored dashboard no longer exists", () => {
    localStorage.setItem("loads-variable-selected-dashboard", "removed-dashboard");

    expect(useVariablesStore().selectedDashboard).toBe(OVERVIEW);
  });

  describe("selecting sails", () => {
    it("returns to the overview when the selected sail dashboard is no longer in the sailset", () => {
      const store = useVariablesStore();
      store.setSelectedSails(sailSelection({ [PositionId.ForeOuter]: SailId.A2 }));
      store.setDashboard(SailId.A2);

      store.setSelectedSails(sailSelection({ [PositionId.ForeOuter]: SailId.A3 }));

      expect(store.selectedDashboard).toBe(OVERVIEW);
    });

    it("keeps the selected sail dashboard while that sail stays in the sailset", () => {
      const store = useVariablesStore();
      store.setSelectedSails(sailSelection({ [PositionId.ForeOuter]: SailId.A2 }));
      store.setDashboard(SailId.A2);

      store.setSelectedSails(
        sailSelection({ [PositionId.ForeOuter]: SailId.A2, [PositionId.Main]: SailId.FullMain }),
      );

      expect(store.selectedDashboard.id).toBe(SailId.A2);
    });

    it("keeps the dynamic dashboard whatever sails are selected", () => {
      const store = useVariablesStore();
      store.setDashboard(DashboardType.Dynamic);

      store.setSelectedSails(sailSelection({ [PositionId.Main]: SailId.Trisail }));

      expect(store.selectedDashboard.id).toBe(DashboardType.Dynamic);
    });
  });

  it("queries the overhoist of each mast lock it shows", () => {
    const store = useVariablesStore();
    const withMastLocks = DASHBOARDS.find((dashboard) =>
      dashboard.groups.some((group) => group.variables.some(([id]) => id === "mast-lock-main-1")),
    )!;
    store.setDashboard(withMastLocks.id);

    expect(store.currentVariables).toContain("mast-overhoist-main-1");
    // boom locks have no overhoist counterpart
    expect(store.currentVariables).toContain("mast-lock-main-boom-1");
    expect(store.currentVariables).not.toContain("mast-overhoist-main-boom-1");
  });

  it("combines definitions and actuals per variable", () => {
    const store = useVariablesStore();
    queries.resultOf<QueryVariableDefinition>(VARIABLE_DEFINITIONS).data.value = {
      variables: [{ id: "main-sheet-load", variable: { name: "Main sheet" } }],
    } as unknown as QueryVariableDefinition;
    queries.resultOf<QueryVariableActual>(VARIABLE_ACTUALS).data.value = {
      variables: [{ id: "main-sheet-load", actual: { value: 12 } }],
    } as unknown as QueryVariableActual;

    expect(store.variables.find(({ id }) => id === "main-sheet-load")).toEqual({
      id: "main-sheet-load",
      variable: { name: "Main sheet" },
      actual: { value: 12 },
      reference: undefined,
    });
  });

  it("reads the rigging loads from fiber optics", async () => {
    vi.mocked(mqttGraphqlClient.query).mockReturnValue({
      toPromise: () =>
        Promise.resolve({ data: { fiberOptics: { values: { mmRiggingLoadV1Port: 31 } } } }),
    } as never);
    const store = useVariablesStore();
    queries.resultOf<QueryVariableDefinition>(VARIABLE_DEFINITIONS).data.value = {
      variables: [{ id: "fiber-optic-main-v1-ps", variable: { name: "V1 PT" } }],
    } as unknown as QueryVariableDefinition;

    store.startPolling();
    await vi.advanceTimersByTimeAsync(0);
    store.stopPolling();

    expect(store.variables.find(({ id }) => id === "fiber-optic-main-v1-ps")?.actual).toEqual({
      id: "fiber-optic-main-v1-ps",
      value: 31,
    });
  });

  it("reads the actuals, the apparent wind and the rigging loads when polling starts, then every 5 s", async () => {
    const store = useVariablesStore();
    respondWithWind(95, 12);

    store.startPolling();
    await vi.advanceTimersByTimeAsync(0);
    expect(queries.resultOf(VARIABLE_ACTUALS).executeQuery.mock.calls.length).toBe(1);
    expect(mqttGraphqlCalls(APPARENT_WIND)).toBe(1);
    expect(mqttGraphqlCalls(RIGGING_LOADS)).toBe(1);
    expect(store.currentAWA).toBe(95);
    expect(store.currentAWS).toBe(12);

    await vi.advanceTimersByTimeAsync(5000);
    expect(queries.resultOf(VARIABLE_ACTUALS).executeQuery.mock.calls.length).toBe(2);
    expect(mqttGraphqlCalls(APPARENT_WIND)).toBe(2);
    expect(mqttGraphqlCalls(RIGGING_LOADS)).toBe(2);

    store.stopPolling();
  });

  it("locks the wind range to the current wind conditions", async () => {
    const store = useVariablesStore();
    respondWithWind(95, 12);
    store.startPolling();
    await vi.advanceTimersByTimeAsync(0);
    store.stopPolling();

    store.lockWindConditions();

    expect(store.selectedAWA).toBe(AWA.Downwind);
    expect(store.selectedAWS).toBe("aws_10_15");
  });

  it.each([
    { awa: -95, selectedAWA: AWA.Downwind },
    { awa: -30, selectedAWA: AWA.Upwind },
    { awa: 180, selectedAWA: AWA.Downwind },
    { awa: -180, selectedAWA: AWA.Downwind },
  ])("locks the AWA range on either tack (AWA $awa)", async ({ awa, selectedAWA }) => {
    const store = useVariablesStore();
    store.setAWA(AWA.Reaching);
    respondWithWind(awa, 12);
    store.startPolling();
    await vi.advanceTimersByTimeAsync(0);
    store.stopPolling();

    store.lockWindConditions();

    expect(store.selectedAWA).toBe(selectedAWA);
  });

  it.each([
    { awa: null, aws: 12, selectedAWA: AWA.Reaching, selectedAWS: "aws_10_15" },
    { awa: 95, aws: null, selectedAWA: AWA.Downwind, selectedAWS: "aws_20_25" },
  ])(
    "leaves a selector as it is when its value is missing (AWA $awa, AWS $aws)",
    async ({ awa, aws, selectedAWA, selectedAWS }) => {
      const store = useVariablesStore();
      store.setAWA(AWA.Reaching);
      store.setAWS("aws_20_25");
      respondWithWind(awa, aws);
      store.startPolling();
      await vi.advanceTimersByTimeAsync(0);
      store.stopPolling();

      store.lockWindConditions();

      expect(store.selectedAWA).toBe(selectedAWA);
      expect(store.selectedAWS).toBe(selectedAWS);
    },
  );
});
