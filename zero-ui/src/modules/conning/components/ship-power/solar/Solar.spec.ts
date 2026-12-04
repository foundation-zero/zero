import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import SolarArray from "./SolarArray.vue";
import SolarArrayPanels from "./SolarArrayPanels.vue";
import SolarBimini from "./SolarBimini.vue";
import SolarLine from "./SolarLine.vue";
import { SOLAR_ARRAYS, SOLAR_BIMINIS, SOLAR_PANEL_OPACITY } from "./solar.consts";
import { getSolarPanelOpacity, toSvgPoints } from "./solar.utils";

const [owners, main] = SOLAR_BIMINIS;
const [, aft] = SOLAR_ARRAYS;

const mountBimini = (power: unknown, part?: { y: number; height: number }) => {
  const { bimini: _, arrays: __, ...place } = main;
  return mount(() =>
    h("svg", [
      h(SolarBimini, place, () =>
        h(DerivedValue, { value: power }, () => h(SolarArrayPanels, { peakPower: 10e3, part })),
      ),
    ]),
  );
};

describe("SolarBimini", () => {
  test("draws its outline over the panels of its arrays", () => {
    const paths = mountBimini(5e3).findAll("g > path");

    expect(paths[paths.length - 1].classes()).toContain("fill-none");
    expect(paths[0].attributes("fill")).toMatch(/^url\(#.+\)$/);
  });

  test("shades its panels the stronger the more power the array gives", () => {
    const opacity = (power: unknown) =>
      Number(mountBimini(power).get("path[fill-opacity]").attributes("fill-opacity"));

    expect(opacity(10e3)).toBe(SOLAR_PANEL_OPACITY.max);
    expect(opacity(0)).toBe(SOLAR_PANEL_OPACITY.min);
    expect(opacity(5e3)).toBeGreaterThan(opacity(2e3));
  });

  test("shades only the part an array covers", () => {
    const wrapper = mountBimini(5e3, aft.part);

    expect(wrapper.get("clipPath rect").attributes()).toMatchObject({
      y: String(aft.part.y),
      height: String(aft.part.height),
      width: String(main.width),
    });
    expect(wrapper.get("path[fill-opacity]").attributes("clip-path")).toMatch(/^url\(#.+\)$/);
  });

  test("shades the whole bimini for an array without a part", () => {
    expect(mountBimini(5e3).find("clipPath").exists()).toBe(false);
  });

  test("puts each array on its own bimini", () => {
    expect(owners.arrays.map(({ array }) => array)).toEqual(["owners"]);
    expect(main.arrays.map(({ array }) => array)).toEqual(["aft", "fwd"]);
  });
});

describe("getSolarPanelOpacity", () => {
  test.each([
    [undefined, SOLAR_PANEL_OPACITY.min],
    [-1e3, SOLAR_PANEL_OPACITY.min],
    [2.5e3, 0.2],
    [20e3, SOLAR_PANEL_OPACITY.max],
  ])("shows panels giving %s W of 10 kW at %s", (power, opacity) => {
    expect(getSolarPanelOpacity(power, 10e3)).toBeCloseTo(opacity);
  });
});

describe("SolarLine", () => {
  test("dashes a line through its points and ends it in a dot", () => {
    const points = [
      [0, 10],
      [0, 0],
      [20, 0],
    ] as const;
    const wrapper = mount(() => h("svg", [h(SolarLine, { points })]));

    expect(wrapper.get("polyline").attributes("points")).toBe(toSvgPoints(points));
    expect(wrapper.get("polyline").attributes("stroke-dasharray")).toBeDefined();
    expect(wrapper.get("circle").attributes()).toMatchObject({ cx: "20", cy: "0" });
  });
});

describe("SolarArray", () => {
  const { icon, stub, line } = aft;
  const mountArray = () => mount(() => h("svg", [h(SolarArray, { icon, stub, line })]));

  test("draws its icon and its stub up to the ring", () => {
    const wrapper = mountArray();

    expect(wrapper.get("path").attributes("transform")).toBe(`translate(${icon.x} ${icon.y})`);
    expect(wrapper.get("line").attributes()).toMatchObject({
      x1: String(stub.x),
      y1: String(stub.from),
      y2: String(stub.to),
    });
  });

  test("runs its dashed line on from the top of its stub to its bimini", () => {
    expect(mountArray().get("polyline").attributes("points")).toBe(
      toSvgPoints([[stub.x, stub.from], ...line]),
    );
  });
});
