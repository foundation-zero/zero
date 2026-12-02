import i18n from "@/i18n";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import ThrusterReadings from "./ThrusterReadings.vue";
import { THRUSTERS } from "./thrusters.consts";

const mountInMock = (render: () => ReturnType<typeof h>) =>
  mount(() => h(MockProvider, null, { default: render }), { global: { plugins: [i18n] } });

describe("ThrusterReadings", () => {
  test("lists a thruster's readings, none of them served yet", () => {
    const wrapper = mountInMock(() => h(ThrusterReadings, { sources: THRUSTERS[0].sources }));

    expect(wrapper.findAll("dt").map((dt) => dt.text())).toEqual([
      "Pitch",
      "Speed",
      "Power",
      "Torque",
      "Oil temp",
    ]);
    expect(wrapper.findAll("dd").every((dd) => dd.text().startsWith("-"))).toBe(true);
  });
});
