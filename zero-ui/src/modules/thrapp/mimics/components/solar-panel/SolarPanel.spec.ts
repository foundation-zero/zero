import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { SolarPanelOrientation, SolarPanelSize, solarPanelPeakHeat } from ".";
import { HeatingState } from "..";
import SolarPanel from "./SolarPanel.vue";

describe("solarPanelPeakHeat", () => {
  it("gives a large panel the design peak and a small one its share of the area", () => {
    expect(solarPanelPeakHeat()).toBe(360);
    expect(solarPanelPeakHeat(SolarPanelSize.Small)).toBeCloseTo((360 * 14) / 27);
  });
});

describe("SolarPanel", () => {
  it("swaps the dimensions of a landscape panel", () => {
    const wrapper = mount(SolarPanel, {
      props: { size: SolarPanelSize.Small, orientation: SolarPanelOrientation.Landscape },
    });

    expect(wrapper.attributes("width")).toBe("36");
    expect(wrapper.attributes("height")).toBe("14");
  });

  it("shows its cells and a low heat pipe, but no overlay, by default", () => {
    const wrapper = mount(SolarPanel);

    expect(wrapper.find("[data-slot=solar-panel-overlay]").exists()).toBe(false);
    expect(wrapper.find("[data-slot=solar-panel-grid]").exists()).toBe(true);
    expect(wrapper.get("[data-slot=solar-panel-heat-pipe] path").classes()).toEqual(
      expect.arrayContaining(["fill-none", "stroke-flows-heat-low"]),
    );
  });

  it("shades the panel and its heat pipe by the level of the overlay", () => {
    const wrapper = mount(SolarPanel, { props: { level: HeatingState.HeatingHigh } });

    expect(wrapper.get("[data-slot=solar-panel-overlay]").classes()).toContain("fill-heating-high");
    expect(wrapper.get("[data-slot=solar-panel-heat-pipe] path").classes()).toContain(
      "stroke-flows-heat-high",
    );
  });

  it("hides the cells and the heat pipe", () => {
    const wrapper = mount(SolarPanel, { props: { grid: false, pipes: false } });

    expect(wrapper.find("[data-slot=solar-panel-grid]").exists()).toBe(false);
    expect(wrapper.find("[data-slot=solar-panel-heat-pipe]").exists()).toBe(false);
  });
});
