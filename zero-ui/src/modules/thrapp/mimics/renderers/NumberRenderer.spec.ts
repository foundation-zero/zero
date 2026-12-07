import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import AtmosphericPressureRenderer from "./AtmosphericPressureRenderer.vue";
import NumberRenderer from "./NumberRenderer.vue";
import PowerRenderer from "./PowerRenderer.vue";
import TonnesRenderer from "./TonnesRenderer.vue";

const render = (component: typeof NumberRenderer, props: Record<string, unknown>) =>
  mount(component, { props, global: { plugins: [i18n] } }).text();

describe("formatOptions", () => {
  test.each([
    [26, { signDisplay: "exceptZero" }, "+26"],
    [-49, { signDisplay: "exceptZero" }, "-49"],
    [0.72, { maximumFractionDigits: 2 }, "0.72"],
    [4.8, { maximumFractionDigits: 2 }, "4.8"],
    [80, { maximumFractionDigits: 2 }, "80"],
  ])("formats %d with %o as %s", (value, formatOptions, expected) => {
    expect(render(NumberRenderer, { value, formatOptions })).toBe(expected);
  });

  test("reach the number through a unit renderer", () => {
    expect(
      render(PowerRenderer, { value: 26_000, formatOptions: { signDisplay: "exceptZero" } }),
    ).toBe("+26kW");
  });
});

describe("AtmosphericPressure", () => {
  test("shows whole hectopascals without a thousands separator", () => {
    expect(render(AtmosphericPressureRenderer, { value: 1013.4 })).toBe("1013hPa");
  });
});

describe("Tonnes", () => {
  test("shows whole tonnes", () => {
    expect(render(TonnesRenderer, { value: 99.6 })).toBe("100t");
  });
});
