import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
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

  test("turns a pointer to its angle, and draws none without one", () => {
    const wrapper = mountCompass(() => [
      h(CompassArrow, { angle: 120 }),
      h(CompassWedge, { angle: null }),
    ]);

    const pointers = wrapper.findAll("g");
    expect(pointers).toHaveLength(1);
    expect(pointers[0].attributes("transform")).toBe("rotate(120)");
  });

  test("draws pointers inside the boat relative to its heading", () => {
    const wrapper = mountCompass(() => [
      h(CompassBoat, { heading: 340 }, () => h(CompassArrow, { angle: 90 })),
    ]);

    const [boat, pointer] = wrapper.findAll("g");
    expect(boat.attributes("transform")).toBe("rotate(340)");
    expect(pointer.attributes("transform")).toBe("rotate(90)");
  });

  test("leaves the boat and its pointers out without a heading", () => {
    const wrapper = mountCompass(() => [
      h(CompassBoat, { heading: null }, () => h(CompassLine, { angle: 90 })),
    ]);

    expect(wrapper.find("g").exists()).toBe(false);
  });
});
