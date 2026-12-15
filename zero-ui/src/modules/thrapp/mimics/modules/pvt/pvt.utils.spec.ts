import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { usePvtFlows } from "./pvt.utils";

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

const shownStretches = (flows: ReturnType<typeof usePvtFlows>) =>
  Object.entries(flows)
    .filter(([, value]) => "value" in value && value.value === true)
    .map(([name]) => name);

describe("usePvtFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setValve("pvtMixMainFwd", 0.2);
    setValve("pvtMixMainAft", 0.2);
    setValve("pvtMixOwners", 0.2);
    setValve("pvtMixExchanger", 1);
  });

  it("hides the circuit while no water flows through the strings", () => {
    const flows = usePvtFlows();

    expect(flows.flowing.value).toBe(false);
    expect(flows.fwd.flowing).toBe(false);
    expect(flows.recovers.value).toBe(false);
  });

  it("circulates a group while one of its strings carries flow", () => {
    setFlow("pvtFlowMainString9", 0.5);
    const flows = usePvtFlows();

    expect(flows.flowing.value).toBe(true);
    expect(flows.fwd.flowing).toBe(true);
    expect(flows.fwd.rate).toBe(0.5);
    expect(flows.rate.value).toBe(0.5);
    expect(flows.aft.flowing).toBe(false);
    expect(flows.owners.flowing).toBe(false);
  });

  it("recirculates a warming up group's return to its strings", () => {
    setFlow("pvtFlowOwnersString1", 0.5);
    setValve("pvtMixOwners", 0);
    const flows = usePvtFlows();

    expect(flows.owners.recirculates).toBe(true);
    expect(flows.owners.recovers).toBe(false);
    expect(flows.owners.returnColour).toBe("stroke-flows-heat-low");
    expect(flows.owners.supplyColour).toBe("stroke-flows-heat-low");
    expect(shownStretches(flows)).toEqual(["flowing"]);
  });

  it("sends a recovering group's return to the PCM and takes its supply from the PCM", () => {
    setFlow("pvtFlowMainString1_1", 0.5);
    setFlow("pvtFlowMainAftRecovery", 5);
    setValve("pvtMixMainAft", 1);
    const flows = usePvtFlows();

    expect(flows.aft.recirculates).toBe(false);
    expect(flows.aft.recovers).toBe(true);
    expect(flows.aft.returnColour).toBe("stroke-flows-use-medium");
    expect(flows.aft.supplyColour).toBe("stroke-flows-use-low");
    expect(shownStretches(flows)).toEqual([
      "flowing",
      "recovers",
      "aftOrOwnersRecover",
      "fwdOrAftRecover",
      "pastExchanger",
    ]);
  });

  it("mixes part of a group's return back into its supply while the mix valve is part open", () => {
    setFlow("pvtFlowMainString7_1", 0.5);
    setFlow("pvtFlowMainFwdRecovery", 1);
    const flows = usePvtFlows();

    expect(flows.fwd.recirculates).toBe(true);
    expect(flows.fwd.recovers).toBe(true);
    expect(flows.fwd.returnColour).toBe("stroke-flows-use-medium");
  });

  it("keeps a group's water from the PCM while its recovery flow reads nothing", () => {
    setFlow("pvtFlowMainString3", 1.2);
    setFlow("pvtFlowMainAftRecovery", 0);
    setValve("pvtMixMainAft", 0.21);
    const flows = usePvtFlows();

    expect(flows.aft.recirculates).toBe(true);
    expect(flows.aft.recovers).toBe(false);
    expect(flows.aft.returnColour).toBe("stroke-flows-heat-low");
    expect(shownStretches(flows)).toEqual(["flowing"]);
  });

  it("only shows the risers of the groups that recover", () => {
    setFlow("pvtFlowMainString7_1", 0.5);
    setFlow("pvtFlowOwnersString1", 0.5);
    setFlow("pvtFlowMainFwdRecovery", 5);
    setFlow("pvtFlowOwnersRecovery", 5);
    const flows = usePvtFlows();

    expect(flows.aftOrOwnersRecover.value).toBe(true);
    expect(flows.fwdOrAftRecover.value).toBe(true);

    setFlow("pvtFlowMainFwdRecovery", 0);
    expect(flows.fwdOrAftRecover.value).toBe(false);
  });

  it("splits the supply from the PCM over the seawater exchanger and its bypass by 1047-02", () => {
    setFlow("pvtFlowMainString7_1", 0.5);
    setFlow("pvtFlowMainFwdRecovery", 5);
    setValve("pvtMixExchanger", 0.6);
    const flows = usePvtFlows();

    expect(flows.pastExchanger.value).toBe(true);
    expect(flows.throughExchanger.value).toBe(true);

    setValve("pvtMixExchanger", 0);
    expect(flows.pastExchanger.value).toBe(false);
  });
});
