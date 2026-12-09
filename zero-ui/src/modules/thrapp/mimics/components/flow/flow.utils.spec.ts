import { ControlComponentType, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref, Ref } from "vue";
import { ModuleField } from "../../providers";
import { ValvePortName } from "../actuated-valve";
import { useFlowing, usePumpOn, useValveOpen } from "./flow.utils";

const values: Record<string, Ref<unknown>> = {};
const valueOf = ([, , field]: ModuleField) => (values[field] ??= ref());

vi.mock("../../providers", async (importOriginal) => ({
  ...(await importOriginal()),
  getMimicDataProvider: () => ({ getSensorValue: valueOf, getControlValue: valueOf }),
}));

const stamp = <T>(value: T) => ({ value, timestamp: new Date() });
const valve: ModuleField<SensorComponentType.Valve> = [
  SensorComponentType.Valve,
  "thrusters",
  "valve",
  null,
];
const flow = (field: string): ModuleField<SensorComponentType.Flow> => [
  SensorComponentType.Flow,
  "thrusters",
  field,
  null,
];
const pump: ModuleField<ControlComponentType.Pump> = [
  ControlComponentType.Pump,
  "thrusters",
  "pump",
  null,
];

describe("flow utils", () => {
  beforeEach(() => Object.keys(values).forEach((field) => delete values[field]));

  it.each([
    { position: 1, a: true, b: false },
    { position: 0, a: false, b: true },
    { position: 0.4, a: true, b: true },
    { position: undefined, a: false, b: false },
  ])("opens port A=$a and B=$b at position $position", ({ position, a, b }) => {
    valueOf(valve).value = position === undefined ? undefined : { positionRel: stamp(position) };

    expect(useValveOpen(valve).value).toBe(a);
    expect(useValveOpen(valve, ValvePortName.A).value).toBe(a);
    expect(useValveOpen(valve, ValvePortName.B).value).toBe(b);
  });

  it("flows while any of the flow sensors measures a flow", () => {
    const flowing = useFlowing([flow("first"), flow("second")]);
    expect(flowing.value).toBe(false);

    valueOf(flow("first")).value = { flow: stamp(0) };
    valueOf(flow("second")).value = { flow: stamp(12) };
    expect(flowing.value).toBe(true);
  });

  it("follows whether a pump is switched on", () => {
    const on = usePumpOn(pump);
    expect(on.value).toBe(false);

    valueOf(pump).value = { on: stamp(true), dutypoint: stamp(0.5) };
    expect(on.value).toBe(true);
  });
});
