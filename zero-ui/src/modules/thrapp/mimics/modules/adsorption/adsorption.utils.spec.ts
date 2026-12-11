import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { useAdsorptionFlows } from "./adsorption.utils";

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

const shownStretches = (flows: ReturnType<typeof useAdsorptionFlows>) =>
  Object.entries(flows)
    .filter(([, value]) => value.value === true)
    .map(([name]) => name);

describe("useAdsorptionFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setFlow("adsorptionFlowHot", 20);
    setFlow("adsorptionFlowHt", 20);
    setFlow("adsorptionFlowWaste", 50);
    setFlow("adsorptionFlowDhw", 50);
    setFlow("coolingFlowAdsorption", 5);
    // The valves as THRS control starts them.
    setValve("adsorptionMixHot", 1);
    setValve("adsorptionMixWaste", 1);
    setValve("adsorptionSwitchDhw", 1);
    setValve("adsorptionFlowcontrolWaste", 0);
  });

  it("hides the circuits while no water flows through them", () => {
    setFlow("adsorptionFlowHot", 0);
    setFlow("adsorptionFlowHt", 0);
    setFlow("adsorptionFlowWaste", 0);
    setFlow("adsorptionFlowDhw", 0);
    setFlow("coolingFlowAdsorption", 0);
    const flows = useAdsorptionFlows();

    expect(flows.hotFlowing.value).toBe(false);
    expect(flows.wasteFlowing.value).toBe(false);
    expect(flows.coolingFlowing.value).toBe(false);
  });

  it("heats the hot circuit through the HT exchanger and gives the waste heat to the DHW while cooling", () => {
    const flows = useAdsorptionFlows();

    expect(shownStretches(flows)).toEqual([
      "hotFlowing",
      "throughHotExchanger",
      "wasteFlowing",
      "throughDhwExchanger",
      "seawaterBypassOpen",
      "coolingFlowing",
    ]);
    expect(flows.hotColour.value).toBe("text-flows-heat-high");
    expect(flows.wasteColour.value).toBe("text-flows-use-high");
    expect(flows.hotRate.value).toBe(20);
    expect(flows.wasteRate.value).toBe(50);
    expect(flows.coolingRate.value).toBe(5);
  });

  it("warms the hot circuit up past the HT exchanger while 1046-02 is on B", () => {
    setValve("adsorptionMixHot", 0);
    setFlow("adsorptionFlowHt", 0);
    const flows = useAdsorptionFlows();

    expect(flows.throughHotExchanger.value).toBe(false);
    expect(flows.hotBypassOpen.value).toBe(true);
    expect(flows.hotColour.value).toBe("text-flows-use-high");
  });

  it("mixes the hot supply from the HT exchanger and the chiller's return", () => {
    setValve("adsorptionMixHot", 0.6);
    setFlow("adsorptionFlowHt", 12);
    const flows = useAdsorptionFlows();

    expect(flows.throughHotExchanger.value).toBe(true);
    expect(flows.hotBypassOpen.value).toBe(true);
    expect(flows.hotColour.value).toBe("text-flows-heat-high");
  });

  it("keeps the waste heat in its circuit while the DHW exchanger is switched off", () => {
    setValve("adsorptionSwitchDhw", 0);
    setValve("adsorptionFlowcontrolWaste", 1);
    setFlow("adsorptionFlowDhw", 0);
    const flows = useAdsorptionFlows();

    expect(flows.throughDhwExchanger.value).toBe(false);
    expect(flows.wasteBypassOpen.value).toBe(true);
    expect(flows.wasteColour.value).toBe("text-flows-heat-medium");
  });

  it("splits the waste heat over the DHW exchanger and its bypass by 1062-03", () => {
    setValve("adsorptionFlowcontrolWaste", 0.4);
    setFlow("adsorptionFlowDhw", 30);
    const flows = useAdsorptionFlows();

    expect(flows.throughDhwExchanger.value).toBe(true);
    expect(flows.wasteBypassOpen.value).toBe(true);
    expect(flows.wasteColour.value).toBe("text-flows-use-high");
  });

  it("keeps water off the exchangers whose flow sensors read 0, even with their valves open", () => {
    setValve("adsorptionMixHot", 1);
    setValve("adsorptionSwitchDhw", 1);
    setFlow("adsorptionFlowHt", 0);
    setFlow("adsorptionFlowDhw", 0);
    const flows = useAdsorptionFlows();

    expect(flows.hotFlowing.value).toBe(true);
    expect(flows.throughHotExchanger.value).toBe(false);
    expect(flows.hotColour.value).toBe("text-flows-use-high");
    expect(flows.wasteFlowing.value).toBe(true);
    expect(flows.throughDhwExchanger.value).toBe(false);
    expect(flows.wasteColour.value).toBe("text-flows-heat-medium");
  });

  it("cools part of the waste supply with seawater while 1047-01 mixes", () => {
    setValve("adsorptionMixWaste", 0.3);
    const flows = useAdsorptionFlows();

    expect(flows.seawaterBypassOpen.value).toBe(true);
    expect(flows.seawaterOpen.value).toBe(true);
  });

  it("cools all of the waste supply with seawater while 1047-01 is on B", () => {
    setValve("adsorptionMixWaste", 0);
    const flows = useAdsorptionFlows();

    expect(flows.seawaterBypassOpen.value).toBe(false);
    expect(flows.seawaterOpen.value).toBe(true);
  });
});
