import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { usePvtOwnersFlows } from "./pvt-owners.utils";

const values: Record<string, Ref<unknown>> = {};
const valueOf = ([, , field]: ModuleField) => (values[field] ??= ref());

vi.mock("../../providers", async (importOriginal) => ({
  ...(await importOriginal()),
  getMimicDataProvider: () => ({ getSensorValue: valueOf, getControlValue: valueOf }),
}));

const stamp = <T>(value: T) => ({ value, timestamp: new Date() });
const set = (field: string, value: unknown) => {
  values[field] ??= ref();
  values[field].value = value;
};
const setFlow = (field: string, flow: number) => set(field, { flow: stamp(flow) });
const setValve = (field: string, position: number) => set(field, { positionRel: stamp(position) });

const flowingStrings = (flows: ReturnType<typeof usePvtOwnersFlows>) =>
  Object.entries(flows.strings)
    .filter(([, flowing]) => flowing)
    .map(([string]) => string);

describe("usePvtOwnersFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setValve("pvtMixOwners", 0);
  });

  it("hides the bimini while no water flows through its strings", () => {
    const flows = usePvtOwnersFlows();

    expect(flows.flowing.value).toBe(false);
    expect(flowingStrings(flows)).toEqual([]);
  });

  it("shows only the strings that carry water", () => {
    setFlow("pvtFlowOwnersString2", 0.5);
    setFlow("pvtFlowOwnersString5", 0.5);
    setFlow("pvtFlowOwnersString6", 0);
    const flows = usePvtOwnersFlows();

    expect(flows.flowing.value).toBe(true);
    expect(flows.rate.value).toBe(1);
    expect(flowingStrings(flows)).toEqual(["2", "5"]);
  });

  it("colours the bimini as heat while it only warms up", () => {
    const flows = usePvtOwnersFlows();

    expect(flows.colour.value).toBe("stroke-flows-heat-medium");
    expect(flows.headerColour.value).toBe("fill-flows-heat-arrow");
  });

  it("colours the bimini as use while its water goes to the PCM", () => {
    setFlow("pvtFlowOwnersRecovery", 2);
    const flows = usePvtOwnersFlows();

    expect(flows.colour.value).toBe("stroke-flows-use-medium");
    expect(flows.headerColour.value).toBe("fill-flows-use-arrow");
  });

  it("keeps the bimini in heat while 1043-01 is open on A but the PCM takes no water", () => {
    setFlow("pvtFlowOwnersString3", 0.8);
    setFlow("pvtFlowOwnersRecovery", 0);
    setValve("pvtMixOwners", 0.2);
    const flows = usePvtOwnersFlows();

    expect(flows.colour.value).toBe("stroke-flows-heat-medium");
    expect(flows.headerColour.value).toBe("fill-flows-heat-arrow");
  });
});
