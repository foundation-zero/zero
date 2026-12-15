import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { useDrivesFlows, useShorepowerFlows } from "./drives.utils";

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
const setValve = (field: string, position: number) => set(field, { positionRel: stamp(position) });
const setFlow = (field: string, flow: number) => set(field, { flow: stamp(flow) });

const DRIVE_FIELDS = ["Aft1", "Aft2", "Fwd1", "Fwd2"];

/**
 * The switch valves as the THRS controller sets them on shore power or under propulsion, with the
 * water their flow sensors then measure; on shore power the return also passes the DHW exchanger.
 */
const setMode = (mode: "shorepower" | "propulsion") => {
  const onShorepower = mode === "shorepower" ? 1 : 0;
  setValve("drivesSwitchShorepowerSupply", onShorepower);
  setValve("drivesSwitchShorepowerReturn", onShorepower);
  setFlow("drivesFlowShorepower", onShorepower * 20);
  for (const drive of DRIVE_FIELDS) {
    setValve(`drivesSwitchPropdrive${drive}`, 1 - onShorepower);
    setFlow(`drivesFlowPropdrive${drive}`, (1 - onShorepower) * 30);
  }
  setFlow("drivesFlowRecovery", onShorepower * 20);
};

const shownStretches = (flows: ReturnType<typeof useDrivesFlows>) =>
  Object.entries(flows)
    .filter(([, value]) => value.value === true)
    .map(([name]) => name);

describe("useDrivesFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setValve("drivesMixExchanger", 1);
    setValve("drivesMixRecovery", 1);
    set("drivesPump1", { on: stamp(true), dutypoint: stamp(0.5) });
    set("drivesPump2", { on: stamp(false), dutypoint: stamp(0) });
  });

  it("hides the circuit while no water flows through the converters or the drives", () => {
    setMode("propulsion");
    DRIVE_FIELDS.forEach((drive) => setFlow(`drivesFlowPropdrive${drive}`, 0));

    expect(useDrivesFlows().flowing.value).toBe(false);
  });

  it("runs the supply through the shore power converters and the DHW exchanger on shore power", () => {
    setMode("shorepower");

    expect(shownStretches(useDrivesFlows())).toEqual([
      "flowing",
      "pump1On",
      "heatDumpBypassed",
      "aftOrShorepower",
      "shorepower",
      "recovers",
    ]);
  });

  it("runs the supply through the prop drives under propulsion", () => {
    setMode("propulsion");
    setFlow("drivesFlowRecovery", 25);
    const flows = useDrivesFlows();

    expect(flows.rate.value).toBe(120);
    expect(shownStretches(flows)).toEqual([
      "flowing",
      "pump1On",
      "heatDumpBypassed",
      "aftOrShorepower",
      "aft",
      "aft1",
      "aft2",
      "fwd",
      "fwd1",
      "fwd2",
      "propulsion",
      "recovers",
    ]);
  });

  it("leaves out a side's drives while their flow sensors read nothing", () => {
    setMode("propulsion");
    setFlow("drivesFlowPropdriveAft1", 0);
    setFlow("drivesFlowPropdriveAft2", 0);
    const flows = useDrivesFlows();

    expect(flows.aft.value).toBe(false);
    expect(flows.aftOrShorepower.value).toBe(false);
    expect(flows.fwd.value).toBe(true);
    expect(flows.propulsion.value).toBe(true);
  });

  it("leaves out a drive while its flow sensor reads nothing", () => {
    setMode("propulsion");
    setFlow("drivesFlowPropdriveFwd2", 0);
    const flows = useDrivesFlows();

    expect(flows.fwd1.value).toBe(true);
    expect(flows.fwd2.value).toBe(false);
    expect(flows.fwd.value).toBe(true);
  });

  it("follows the flow sensors, not the valves, where a stretch has a sensor of its own", () => {
    setMode("propulsion");
    setValve("drivesSwitchShorepowerSupply", 1);
    setValve("drivesSwitchShorepowerReturn", 1);
    setFlow("drivesFlowShorepower", 0);
    setFlow("drivesFlowPropdriveAft1", 0);
    setFlow("drivesFlowRecovery", 0);
    const flows = useDrivesFlows();

    expect(flows.shorepower.value).toBe(false);
    expect(flows.aft1.value).toBe(false);
    expect(flows.aft2.value).toBe(true);
    expect(flows.recovers.value).toBe(false);
  });

  it("splits the supply over the seawater exchanger and its bypass by 1046-01", () => {
    setMode("propulsion");
    setValve("drivesMixExchanger", 0.4);
    const flows = useDrivesFlows();

    expect(flows.heatDumpBypassed.value).toBe(true);
    expect(flows.dumpsHeat.value).toBe(true);
  });

  it("takes the return past the DHW exchanger when 1046-03 is on B", () => {
    setMode("shorepower");
    setValve("drivesMixRecovery", 0);
    setFlow("drivesFlowRecovery", 0);
    const flows = useDrivesFlows();

    expect(flows.recovers.value).toBe(false);
    expect(flows.recoveryBypassed.value).toBe(true);
  });

  it("follows pump 1029 when it takes over from pump 1028", () => {
    setMode("propulsion");
    set("drivesPump1", { on: stamp(false), dutypoint: stamp(0) });
    set("drivesPump2", { on: stamp(true), dutypoint: stamp(0.5) });
    const flows = useDrivesFlows();

    expect(flows.pump1On.value).toBe(false);
    expect(flows.pump2On.value).toBe(true);
  });
});

describe("useShorepowerFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
  });

  it("shows the shore power converters while their flow sensor measures water", () => {
    const { flowing, rate } = useShorepowerFlows();
    expect(flowing.value).toBe(false);

    setFlow("drivesFlowShorepower", 12);
    expect(flowing.value).toBe(true);
    expect(rate.value).toBe(12);
  });
});
