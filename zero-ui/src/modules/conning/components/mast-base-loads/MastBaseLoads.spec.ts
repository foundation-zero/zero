import i18n from "@/i18n";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { MAST_BASE_LOADS } from "./mast-base-loads.consts";
import { getArrowHeadPoints } from "./mast-base-loads.utils";
import MastBaseLoads from "./MastBaseLoads.vue";

describe("MastBaseLoads", () => {
  test("draws a load arrow per mast and names them, none served yet", () => {
    const wrapper = mount(() => h(MockProvider, null, () => h(MastBaseLoads)), {
      global: { plugins: [i18n] },
    });

    expect(wrapper.findAll("polygon")).toHaveLength(2);
    expect(wrapper.findAll("dt").map((dt) => dt.text())).toEqual(["Mizzen", "Main"]);
    expect(wrapper.findAll("dd").every((dd) => dd.text().startsWith("-"))).toBe(true);
  });

  test("points an arrowhead at the waterline", () => {
    const { waterline, arrowHead } = MAST_BASE_LOADS;

    expect(getArrowHeadPoints(100)).toBe(
      `${100 - arrowHead.width / 2},${waterline - arrowHead.length} ${100 + arrowHead.width / 2},${waterline - arrowHead.length} 100,${waterline}`,
    );
  });
});
