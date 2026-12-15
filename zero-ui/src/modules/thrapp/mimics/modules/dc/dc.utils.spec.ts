import { beforeEach, describe, expect, it, vi } from "vitest";
import { isRef, ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { useDcFlows, useDcGroupFlows } from "./dc.utils";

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

const GROUP_FLOWS = {
  aft: ["dcFlowAft1", "dcFlowAft2", "dcFlowAft3", "dcFlowAft4"],
  ugrid: ["dcFlowUgrid1", "dcFlowUgrid2"],
  fwd: ["dcFlowFwd1", "dcFlowFwd2"],
};
/** What each group returns to the ring: 1057-25 AFT, 1058-06 ugrid, 1057-26 FWD. */
const RETURN_FLOWS = ["dcFlowAftReturn", "dcFlowUgridReturn", "dcFlowFwdReturn"];

/** Positions are the share through A: the mix valves take A from the ring, B from the group. */
const setMixes = (position: number) => {
  setValve("dcMixAft", position);
  setValve("dcMixUgrid", position);
  setValve("dcMixFwd", position);
};

const shownStretches = (flows: ReturnType<typeof useDcFlows>) =>
  Object.entries(flows).flatMap(([name, value]) => {
    if (isRef(value)) return value.value === true ? [name] : [];

    return Object.entries(value)
      .filter(([, shown]) => shown === true)
      .map(([stretch]) => `${name}.${stretch}`);
  });

describe("useDcFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    Object.values(GROUP_FLOWS)
      .flat()
      .forEach((field) => setFlow(field, 5));
    RETURN_FLOWS.forEach((field) => setFlow(field, 10));
    setMixes(1);
    setValve("dcMixRecovery", 0);
    setFlow("dcFlowRecovery", 0);
    setValve("dcMixExchanger", 1);
  });

  it("hides the circuit while no water flows through the converters", () => {
    Object.values(GROUP_FLOWS)
      .flat()
      .forEach((field) => setFlow(field, 0));

    expect(shownStretches(useDcFlows())).toEqual([]);
  });

  it("sends warm groups' water around the ring and back past the DHW heat exchanger", () => {
    const flows = useDcFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      "aft.flowing",
      "aft.toRing",
      "ugrid.flowing",
      "ugrid.toRing",
      "fwd.flowing",
      "fwd.toRing",
      "ringFlows",
      "recirculates",
      "bypassesExchanger",
    ]);
    expect(flows.aft.supplyColour).toBe("stroke-flows-use-medium");
    expect(flows.aft.returnColour).toBe("stroke-flows-use-high");
    expect(flows.rate.value).toBe(40);
  });

  it("keeps a cold group's water to itself while it warms up", () => {
    setValve("dcMixAft", 0);
    setFlow("dcFlowAftReturn", 0);
    const flows = useDcFlows();

    expect(flows.aft.warmsUp).toBe(true);
    expect(flows.aft.toRing).toBe(false);
    expect(flows.aft.supplyColour).toBe("stroke-flows-heat-high");
    expect(flows.aft.returnColour).toBe("stroke-flows-heat-high");
    expect(flows.ringFlows.value).toBe(true);
  });

  it("feeds a warming group from both its own return and the ring", () => {
    setValve("dcMixUgrid", 0.4);
    const flows = useDcFlows();

    expect(flows.ugrid.warmsUp).toBe(true);
    expect(flows.ugrid.toRing).toBe(true);
  });

  it("leaves the ring still while every group warms up", () => {
    setMixes(0);
    RETURN_FLOWS.forEach((field) => setFlow(field, 0));
    const flows = useDcFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      "aft.flowing",
      "aft.warmsUp",
      "ugrid.flowing",
      "ugrid.warmsUp",
      "fwd.flowing",
      "fwd.warmsUp",
    ]);
  });

  it("keeps a group's water from the ring while its return flow reads nothing", () => {
    setFlow("dcFlowAftReturn", 0);
    const flows = useDcFlows();

    expect(flows.aft.flowing).toBe(true);
    expect(flows.aft.toRing).toBe(false);
    expect(flows.ugrid.toRing).toBe(true);
    expect(flows.ringFlows.value).toBe(true);
  });

  it("only shows a group while water flows through its converters", () => {
    GROUP_FLOWS.fwd.forEach((field) => setFlow(field, 0));
    const flows = useDcFlows();

    expect(flows.fwd.flowing).toBe(false);
    expect(flows.fwd.toRing).toBe(false);
    expect(flows.ringFlows.value).toBe(true);
  });

  it("recovers the ring's heat through the DHW heat exchanger while 1058-04 measures it", () => {
    setValve("dcMixRecovery", 0.7);
    setFlow("dcFlowRecovery", 20);
    const flows = useDcFlows();

    expect(flows.recovers.value).toBe(true);
    expect(flows.recirculates.value).toBe(true);
  });

  it("shows no water through the DHW heat exchanger while 1058-04 reads nothing", () => {
    setValve("dcMixRecovery", 0.7);
    const flows = useDcFlows();

    expect(flows.recovers.value).toBe(false);
    expect(flows.recirculates.value).toBe(true);
  });

  it("dumps the ring's heat through the seawater heat exchanger by 1046-05", () => {
    setValve("dcMixExchanger", 0);
    const flows = useDcFlows();

    expect(flows.dumpsHeat.value).toBe(true);
    expect(flows.bypassesExchanger.value).toBe(false);
  });
});

describe("useDcGroupFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    Object.values(GROUP_FLOWS)
      .flat()
      .forEach((field) => setFlow(field, 0));
    setMixes(1);
  });

  it("hides a group while no water flows through its converters", () => {
    const { flowing, branches } = useDcGroupFlows("ugrid");

    expect(flowing.value).toBe(false);
    expect(branches.value).toEqual([false, false]);
  });

  it("shows each converter's branch from the top down while its flow sensor measures water", () => {
    setFlow("dcFlowAft3", 4);
    setFlow("dcFlowAft1", 9);
    const { flowing, rate, branches } = useDcGroupFlows("aft");

    expect(flowing.value).toBe(true);
    expect(branches.value).toEqual([false, true, false, true]);
    expect(rate.value).toBe(13);
  });

  it("colours a group's lines as its warmup while its mix valve keeps some of its return", () => {
    setFlow("dcFlowFwd1", 5);
    setValve("dcMixFwd", 0.5);
    const { supplyColour, returnColour } = useDcGroupFlows("fwd");

    expect(supplyColour.value).toBe("stroke-flows-heat-high");
    expect(returnColour.value).toBe("stroke-flows-heat-high");
  });
});
