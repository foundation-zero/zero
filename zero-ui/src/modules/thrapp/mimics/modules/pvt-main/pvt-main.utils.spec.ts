import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { usePvtMainFlows } from "./pvt-main.utils";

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

const flowingStrings = (flows: ReturnType<typeof usePvtMainFlows>) =>
  Object.entries(flows.strings)
    .filter(([, flowing]) => flowing)
    .map(([string]) => string);

describe("usePvtMainFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setValve("pvtMixMainAft", 0);
    setValve("pvtMixMainFwd", 0);
  });

  it("hides both banks while no water flows through their strings", () => {
    const flows = usePvtMainFlows();

    expect(flows.aft.flowing).toBe(false);
    expect(flows.fwd.flowing).toBe(false);
    expect(flowingStrings(flows)).toEqual([]);
  });

  it("shows only the strings that carry water, in their own bank", () => {
    setFlow("pvtFlowMainString3", 0.5);
    setFlow("pvtFlowMainString12", 0);
    const flows = usePvtMainFlows();

    expect(flows.aft.flowing).toBe(true);
    expect(flows.fwd.flowing).toBe(false);
    expect(flowingStrings(flows)).toEqual(["3"]);
  });

  it("shows a two-panel string's trunk while either of its panels carries water", () => {
    setFlow("pvtFlowMainString11_2", 0.5);
    const flows = usePvtMainFlows();

    expect(flows.fwd.flowing).toBe(true);
    expect(flowingStrings(flows)).toEqual(["11", "11.2"]);
  });

  it("colours a warming up bank as heat", () => {
    setFlow("pvtFlowMainString1_1", 0.5);
    const flows = usePvtMainFlows();

    expect(flows.aft.colour).toBe("stroke-flows-heat-medium");
    expect(flows.aft.headerColour).toBe("fill-flows-heat-arrow");
  });

  it("colours a bank as use while its water goes to the PCM", () => {
    setFlow("pvtFlowMainString7_1", 0.5);
    setFlow("pvtFlowMainFwdRecovery", 3);
    const flows = usePvtMainFlows();

    expect(flows.fwd.colour).toBe("stroke-flows-use-medium");
    expect(flows.fwd.headerColour).toBe("fill-flows-use-arrow");
    expect(flows.fwd.rate).toBe(0.5);
    expect(flows.aft.colour).toBe("stroke-flows-heat-medium");
  });

  it("keeps a bank in heat while its mix valve is open on A but the PCM takes no water", () => {
    setFlow("pvtFlowMainString3", 1.2);
    setFlow("pvtFlowMainAftRecovery", 0);
    setValve("pvtMixMainAft", 0.21);
    const flows = usePvtMainFlows();

    expect(flows.aft.colour).toBe("stroke-flows-heat-medium");
    expect(flows.aft.headerColour).toBe("fill-flows-heat-arrow");
  });
});
