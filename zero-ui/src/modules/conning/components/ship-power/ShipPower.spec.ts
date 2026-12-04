import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { h, ref } from "vue";
import { SHIP_POWER } from "./ship-power.consts";
import { getShipPowerScale } from "./ship-power.utils";
import ShipPower from "./ShipPower.vue";

const space = { width: ref(0), height: ref(0) };

vi.mock("@vueuse/core", async (original) => ({
  ...(await original<typeof import("@vueuse/core")>()),
  useElementSize: () => space,
}));

const mountInSpace = (width: number, height: number) => {
  space.width.value = width;
  space.height.value = height;
  return mount(() => h(ShipPower, () => h("span", "content")));
};

describe("ShipPower", () => {
  test("lays the widget out at the design's size and scales it to fit the space, centred", () => {
    const scale = 976 / SHIP_POWER.height;
    const style = mountInSpace(828, 976).get("span").element.parentElement!.style;

    expect([style.width, style.height]).toEqual(["591px", "996px"]);
    expect(style.transform).toBe(
      `translate(${(828 - SHIP_POWER.width * scale) / 2}px, 0px) scale(${scale})`,
    );
  });

  test("centres the widget vertically in a narrow space", () => {
    const style = mountInSpace(295.5, 2000).get("span").element.parentElement!.style;

    expect(style.transform).toBe(`translate(0px, ${(2000 - 498) / 2}px) scale(0.5)`);
  });

  test("hides the widget in a space without size, without overflowing it", () => {
    const wrapper = mountInSpace(0, 0);

    expect(wrapper.classes()).toContain("overflow-hidden");
    expect(wrapper.get("span").element.parentElement!.style.transform).toContain("scale(0)");
  });
});

describe("getShipPowerScale", () => {
  test("fits the widget to the space's height when the space is wide", () => {
    expect(getShipPowerScale(828, 976)).toBeCloseTo(976 / 996);
  });

  test("fits the widget to the space's width when the space is narrow", () => {
    expect(getShipPowerScale(295.5, 2000)).toBeCloseTo(0.5);
  });

  test("draws nothing in a space without size", () => {
    expect(getShipPowerScale(0, 976)).toBe(0);
  });
});
