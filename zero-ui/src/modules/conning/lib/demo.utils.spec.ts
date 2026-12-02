import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { describe, expect, test } from "vitest";
import { effectScope, ref } from "vue";
import { demoFrom, demoNumber, demoState, getDemoValue, withDemo } from "./demo.utils";

const placeholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");

const run = (demo: ReturnType<typeof demoNumber>) => {
  const scope = effectScope();
  const value = scope.run(() => demo(() => undefined))!.value;
  scope.stop();
  return value;
};

describe("withDemo", () => {
  test("gives only that source a demo value", () => {
    const demo = demoNumber(0, 1);
    const source = withDemo(placeholder(), demo);

    expect(getDemoValue(source)).toBe(demo);
    expect(getDemoValue(placeholder())).toBeUndefined();
  });

  test("makes numbers within their range and states from their list", () => {
    expect(run(demoNumber(10, 20))).toBeGreaterThanOrEqual(10);
    expect(run(demoNumber(10, 20))).toBeLessThanOrEqual(20);
    expect(["a", "b"]).toContain(run(demoState(["a", "b"])));
  });
});

describe("demoFrom", () => {
  test("works a value out from other sources' demo values", () => {
    const stateOfCharge = placeholder();
    const energy = demoFrom([stateOfCharge], (soc) => soc * 4.8);

    const value = energy((source) => (source === stateOfCharge ? ref(0.5) : undefined));

    expect(value.value).toBeCloseTo(2.4);
  });

  test("is unknown while one of them is", () => {
    expect(demoFrom([placeholder()], (soc) => soc)(() => undefined).value).toBeUndefined();
  });
});
