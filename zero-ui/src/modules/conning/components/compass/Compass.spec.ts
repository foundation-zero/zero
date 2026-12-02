import i18n from "@/i18n";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { COMPASS_MINOR_TICKS } from "./compass.consts";
import Compass from "./Compass.vue";
import CompassArrow from "./CompassArrow.vue";
import CompassBoat from "./CompassBoat.vue";
import CompassLine from "./CompassLine.vue";
import CompassWedge from "./CompassWedge.vue";

const mountCompass = (render: () => ReturnType<typeof h>[]) =>
  mount(() => h(Compass, { "aria-label": "Wind" }, { default: render }), {
    global: { plugins: [i18n] },
  });

describe("Compass", () => {
  test("marks north, east, south and west", () => {
    const wrapper = mountCompass(() => []);

    expect(wrapper.findAll("text").map((text) => text.text())).toEqual(["N", "E", "S", "W"]);
    expect(wrapper.get("svg").attributes("aria-label")).toBe("Wind");
  });

  test("puts four short ticks evenly between each pair of long ones", () => {
    expect(COMPASS_MINOR_TICKS).toHaveLength(32);
    expect(COMPASS_MINOR_TICKS.slice(0, 4)).toEqual([9, 18, 27, 36]);
  });

  test("turns a pointer to its angle, and draws none without one", () => {
    const wrapper = mountCompass(() => [
      h(CompassArrow, { angle: 120 }),
      h(CompassWedge, { from: 340, angle: null }),
    ]);

    const pointers = wrapper.findAll("g[transform]");
    expect(pointers).toHaveLength(1);
    expect(pointers[0].attributes("transform")).toBe("rotate(120)");
  });

  test("draws pointers inside the boat relative to its heading", () => {
    const wrapper = mountCompass(() => [
      h(CompassBoat, { heading: 340 }, () => h(CompassArrow, { angle: 90 })),
    ]);

    const [boat, pointer] = wrapper.findAll("g[transform]");
    expect(boat.attributes("transform")).toBe("rotate(340)");
    expect(pointer.attributes("transform")).toBe("rotate(90)");
  });

  test("fills the sector between two angles the short way round", () => {
    const wrapper = mountCompass(() => [h(CompassWedge, { from: 340, angle: 330 })]);

    // Anticlockwise from 340° to 330°: the arc's sweep flag is 0.
    expect(wrapper.get("path").attributes("d")).toMatch(/A42 42 0 0 0 /);
  });

  test("leaves the boat and its pointers out without a heading", () => {
    const wrapper = mountCompass(() => [
      h(CompassBoat, { heading: null }, () => h(CompassLine, { angle: 90 })),
    ]);

    expect(wrapper.find("g[transform]").exists()).toBe(false);
  });

  test("reads the angles from the field values around the parts", () => {
    const wrapper = mountCompass(() => [
      h(DerivedValue, { value: 340 }, () =>
        h(CompassBoat, null, () => h(DerivedValue, { value: 90 }, () => h(CompassArrow))),
      ),
      h(DerivedValue, { value: 120 }, () => h(CompassArrow)),
    ]);

    expect(wrapper.findAll("g[transform]").map((g) => g.attributes("transform"))).toEqual([
      "rotate(340)",
      "rotate(90)",
      "rotate(120)",
    ]);
  });

  test("draws no boat, and nothing relative to it, while the heading field is unknown", () => {
    const wrapper = mountCompass(() => [
      h(DerivedValue, { value: undefined }, () =>
        h(CompassBoat, null, () => h(DerivedValue, { value: 90 }, () => h(CompassArrow))),
      ),
    ]);

    expect(wrapper.find("g[transform]").exists()).toBe(false);
  });
});
