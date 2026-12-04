import i18n from "@/i18n";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import SpeedReadings from "./SpeedReadings.vue";
import WindAndDirection from "./WindAndDirection.vue";

const mountInMock = (render: () => ReturnType<typeof h>) =>
  mount(() => h(MockProvider, null, { default: render }), { global: { plugins: [i18n] } });

describe("WindAndDirection", () => {
  test("draws no pointers while nothing is served, but lists every value", () => {
    const wrapper = mountInMock(() => h(WindAndDirection));

    expect(wrapper.find("svg g[transform]").exists()).toBe(false);
    expect(wrapper.findAll("li").map((li) => li.text())).toEqual([
      "TWD: -",
      "TWA: -",
      "TWS: -kts",
      "AWA: -",
      "AWS: -kts",
      "Heading: -",
      "Bearing: - / -",
    ]);
  });
});

describe("SpeedReadings", () => {
  test("lists the speed over ground and through the water", () => {
    const wrapper = mountInMock(() => h(SpeedReadings));

    expect(wrapper.findAll("dt").map((dt) => dt.text())).toEqual(["SOG", "STW"]);
  });
});
