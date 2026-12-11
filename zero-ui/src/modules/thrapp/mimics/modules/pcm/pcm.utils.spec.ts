import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { usePcmFlows } from "./pcm.utils";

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
const setPump = (on: boolean) => set("pcmPump", { on: stamp(on), dutypoint: stamp(on ? 0.5 : 0) });

/** The switch valves as the THRS controller sets them in a mode; open is 1, closed 0. */
const setSwitches = ({
  chargingSupply,
  discharging,
  chargingReturn,
  consumers,
}: Record<string, number>) => {
  setValve("pcmSwitchChargingSupply", chargingSupply);
  setValve("pcmSwitchDischarging", discharging);
  setValve("pcmSwitchChargingReturn", chargingReturn);
  setValve("pcmSwitchConsumers", consumers);
};
const IDLE = { chargingSupply: 0, discharging: 0, chargingReturn: 0, consumers: 1 };
const SUPPLYING = { chargingSupply: 0, discharging: 1, chargingReturn: 0, consumers: 1 };
const CHARGING = { chargingSupply: 1, discharging: 0, chargingReturn: 1, consumers: 1 };
const BOOSTING = { chargingSupply: 1, discharging: 1, chargingReturn: 0, consumers: 0 };

/** The flows through the consumers' exchangers and their bypass. */
const setConsumers = ({ dhw, adsorption, bypass }: Record<string, number>) => {
  setFlow("consumersFlowDhw", dhw);
  setFlow("consumersFlowAdsorption", adsorption);
  setFlow("consumersFlowBypass", bypass);
};

/** The flows through the four battery modules. */
const setBatteries = (flow: number) => {
  setFlow("pcmFlowModule1", flow);
  setFlow("pcmFlowModule2", flow);
  setFlow("pcmFlowModule3", flow);
  setFlow("pcmFlowModule4", flow);
};

const stopProducers = () => {
  setFlow("pvtTotalFlow", 0);
  setFlow("thrustersFlowRecovery", 0);
};

const shownStretches = (flows: ReturnType<typeof usePcmFlows>) =>
  Object.entries(flows)
    .filter(([name, value]) => name !== "colour" && value.value === true)
    .map(([name]) => name);

const PRODUCERS = ["pvtSupplies", "thrustersSupply", "producersSupply"];
const BATTERIES = [
  "batteries",
  "batteries2To4",
  "batteries3To4",
  "battery1",
  "battery2",
  "battery3",
  "battery4",
  "batteries1To2",
  "batteries1To3",
];
const EXCHANGERS = ["consumers", "dhw", "pastDhw", "adsorption"];

describe("usePcmFlows", () => {
  beforeEach(() => {
    Object.keys(values).forEach((field) => delete values[field]);
    setFlow("pvtTotalFlow", 10);
    setFlow("thrustersFlowRecovery", 10);
    setBatteries(0);
    setConsumers({ dhw: 10, adsorption: 10, bypass: 0 });
    setPump(false);
  });

  it("hides the circuit while no water flows through it", () => {
    stopProducers();
    setConsumers({ dhw: 0, adsorption: 0, bypass: 0 });

    expect(usePcmFlows().flowing.value).toBe(false);
  });

  it("passes the producers' water past the batteries to the exchangers while idle", () => {
    setSwitches(IDLE);
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      ...PRODUCERS,
      "producersToConsumers",
      ...EXCHANGERS,
    ]);
    expect(flows.colour.value).toBe("text-flows-use-high");
  });

  it("passes the producers' water through the consumers' bypass alone while idle", () => {
    setSwitches(IDLE);
    setConsumers({ dhw: 0, adsorption: 0, bypass: 10 });
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      ...PRODUCERS,
      "producersToConsumers",
      "consumers",
      "pastDhw",
      "bypass",
    ]);
    expect(flows.colour.value).toBe("text-flows-use-low");
  });

  it("pumps the consumers' return through the batteries while supplying", () => {
    setSwitches(SUPPLYING);
    setPump(true);
    setBatteries(10);
    stopProducers();
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      "recirculates",
      ...BATTERIES,
      "sharedReturn",
      "batteriesToConsumers",
      ...EXCHANGERS,
    ]);
    expect(flows.colour.value).toBe("text-flows-fill-high");
    expect(flows.rate.value).toBe(40);
  });

  it("charges the batteries from the producers while charging", () => {
    setSwitches(CHARGING);
    setBatteries(10);
    setConsumers({ dhw: 0, adsorption: 0, bypass: 0 });
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      ...PRODUCERS,
      "toBatteries",
      ...BATTERIES,
      "batteriesToProducers",
      "sharedReturn",
    ]);
    expect(flows.colour.value).toBe("text-flows-heat-high");
  });

  it("keeps supplying open exchangers from the producers while charging", () => {
    setSwitches(CHARGING);
    setBatteries(10);
    const flows = usePcmFlows();

    expect(flows.producersToConsumers.value).toBe(true);
    expect(flows.batteriesToConsumers.value).toBe(false);
    expect(flows.dhw.value).toBe(true);
    expect(flows.colour.value).toBe("text-flows-heat-high");
  });

  it("sends the producers' water through the batteries to the consumers while boosting", () => {
    setSwitches(BOOSTING);
    setPump(true);
    setBatteries(10);
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual([
      "flowing",
      ...PRODUCERS,
      "toBatteries",
      "recirculates",
      ...BATTERIES,
      "sharedReturn",
      "batteriesToConsumers",
      ...EXCHANGERS,
    ]);
    expect(flows.colour.value).toBe("text-flows-heat-medium");
  });

  it("skips a battery that carries no flow", () => {
    setSwitches(SUPPLYING);
    setPump(true);
    setBatteries(10);
    setFlow("pcmFlowModule2", 0);
    const flows = usePcmFlows();

    expect(flows.battery2.value).toBe(false);
    expect(flows.batteries2To4.value).toBe(true);
    expect(flows.batteries1To2.value).toBe(true);
  });

  it("stops the recirculation while the pump is off", () => {
    setSwitches(SUPPLYING);
    setBatteries(10);
    stopProducers();
    const flows = usePcmFlows();

    expect(flows.recirculates.value).toBe(false);
    expect(flows.batteries.value).toBe(true);
  });

  it("follows the flow sensors while the valves are open but nothing passes them", () => {
    setSwitches(CHARGING);
    setPump(true);
    setValve("pcmFlowcontrolModule1", 1);
    setValve("pcmFlowcontrolModule2", 1);
    setValve("consumersFlowcontrolDhw", 1);
    setValve("consumersFlowcontrolAdsorption", 1);
    setConsumers({ dhw: 0, adsorption: 0, bypass: 0 });
    const flows = usePcmFlows();

    expect(shownStretches(flows)).toEqual(["flowing", ...PRODUCERS]);
    expect(flows.colour.value).toBe("text-flows-use-low");
  });

  it("only feeds one producer's legs while the other stands still", () => {
    setSwitches(IDLE);
    setFlow("pvtTotalFlow", 0);
    const flows = usePcmFlows();

    expect(flows.pvtSupplies.value).toBe(false);
    expect(flows.thrustersSupply.value).toBe(true);
    expect(flows.producersSupply.value).toBe(true);
  });
});
