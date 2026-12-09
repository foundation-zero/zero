import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { useThrustersFlows } from "./thrusters.utils";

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

/** The valves as the THRS controller sets them in a mode; positions are the share through A. */
const setValves = ({ switches, recovery, mixRecovery }: Record<string, number>) => {
  setValve("thrustersSwitchAft", switches);
  setValve("thrustersSwitchFwd", switches);
  setValve("thrustersSwitchRecovery", recovery);
  setValve("thrustersMixRecovery", mixRecovery);
};

const shownStretches = (flows: ReturnType<typeof useThrustersFlows>) =>
  Object.entries(flows)
    .filter(([name, value]) => name !== "circuitColour" && value.value === true)
    .map(([name]) => name);

describe("useThrustersFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setFlow("thrustersFlowAft", 10);
    setFlow("thrustersFlowFwd", 10);
    setFlow("thrustersFlowRecovery", 0);
    setValve("thrustersFlowcontrolAft", 1);
    setValve("thrustersFlowcontrolFwd", 1);
    setValve("thrustersMixExchanger", 1);
    set("thrustersPump1", { on: stamp(true), dutypoint: stamp(0.5) });
    set("thrustersPump2", { on: stamp(false), dutypoint: stamp(0) });
  });

  it("hides the circuit while no water flows through the thrusters", () => {
    setFlow("thrustersFlowAft", 0);
    setFlow("thrustersFlowFwd", 0);

    expect(useThrustersFlows().flowing.value).toBe(false);
  });

  it("recirculates the thrusters' return past the PCM while cooling", () => {
    setValves({ switches: 1, recovery: 0, mixRecovery: 0 });
    const flows = useThrustersFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      "pump1On",
      "aftFlowing",
      "fwdFlowing",
      "aftRecirculates",
      "fwdRecirculates",
      "recirculates",
      "bypassOpen",
    ]);
    expect(flows.circuitColour.value).toBe("stroke-flows-heat-high");
  });

  it("sends the thrusters' return through the PCM while recovering", () => {
    setValves({ switches: 0, recovery: 1, mixRecovery: 1 });
    setFlow("thrustersFlowRecovery", 20);
    const flows = useThrustersFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      "pump1On",
      "aftFlowing",
      "fwdFlowing",
      "aftToPcm",
      "fwdToPcm",
      "toPcm",
      "recovers",
      "throughPcm",
      "bypassOpen",
    ]);
    expect(flows.circuitColour.value).toBe("stroke-flows-use-medium");
  });

  it("mixes part of the supply to the PCM back in while warming up", () => {
    setValves({ switches: 0, recovery: 1, mixRecovery: 0.3 });
    setFlow("thrustersFlowRecovery", 6);
    const flows = useThrustersFlows();

    expect(flows.throughPcm.value).toBe(true);
    expect(flows.mixes.value).toBe(true);
    expect(flows.circuitColour.value).toBe("stroke-flows-fill-medium");
  });

  it("only shows a thruster's stretches while its flow sensor measures water", () => {
    setValves({ switches: 0, recovery: 1, mixRecovery: 1 });
    setFlow("thrustersFlowFwd", 0);
    const flows = useThrustersFlows();

    expect(flows.aftToPcm.value).toBe(true);
    expect(flows.fwdFlowing.value).toBe(false);
    expect(flows.fwdToPcm.value).toBe(false);
  });

  it("hides the stretches through the PCM while 1218-01 reads nothing, though 1074 is on A", () => {
    setValves({ switches: 0, recovery: 1, mixRecovery: 1 });
    const flows = useThrustersFlows();

    expect(flows.toPcm.value).toBe(true);
    expect(flows.throughPcm.value).toBe(false);
  });

  it("splits the supply over the seawater exchanger and its bypass by 1214-01", () => {
    setValve("thrustersMixExchanger", 0.6);
    const flows = useThrustersFlows();

    expect(flows.bypassOpen.value).toBe(true);
    expect(flows.exchangerOpen.value).toBe(true);
  });
});
