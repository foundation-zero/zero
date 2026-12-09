import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import DerivedValue from "../providers/DerivedValue.vue";
import RelativeBearingRenderer from "./RelativeBearingRenderer.vue";

const render = (value?: number) =>
  mount(() => h(DerivedValue, { value }, () => h(RelativeBearingRenderer)), {
    global: { plugins: [i18n] },
  }).text();

describe("RelativeBearing", () => {
  test.each([
    [-10, "10°P"],
    [20, "20°S"],
    [0, "0°"],
  ])("shows %d° as %s", (value, expected) => {
    expect(render(value)).toBe(expected);
  });

  test("shows a dash while the bearing is unknown", () => {
    expect(render()).toBe("-");
  });
});
