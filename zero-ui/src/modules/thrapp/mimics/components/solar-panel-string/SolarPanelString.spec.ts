import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import SolarPanelString from "./SolarPanelString.vue";

const mountString = (label: { x: number; y: number; vertical?: boolean }) =>
  mount(SolarPanelString, {
    props: { frame: { d: "M0 0H10V10H0Z" }, panels: [], label },
    slots: { label: "String 6" },
  }).get("foreignObject");

describe("SolarPanelString", () => {
  it("centres its label on the label's position", () => {
    const box = mountString({ x: 100, y: 50 });

    expect([box.attributes("x"), box.attributes("y")]).toEqual(["20", "20"]);
    expect(box.attributes("transform")).toBeUndefined();
  });

  it("turns a vertical label about its centre", () => {
    expect(mountString({ x: 100, y: 50, vertical: true }).attributes("transform")).toBe(
      "rotate(-90 100 50)",
    );
  });
});
