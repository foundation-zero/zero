import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { SHIP_HULL } from "./ship-power.consts";
import { getShipPowerScale, getStripeRows } from "./ship-power.utils";
import ShipHull from "./ShipHull.vue";
import ShipPowerDrawing from "./ShipPowerDrawing.vue";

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

describe("getStripeRows", () => {
  test("runs a stripe every gap, starting a unit in", () => {
    expect(getStripeRows(16, 4)).toEqual([1, 5, 9, 13]);
  });
});

describe("ShipHull", () => {
  test("draws the hull, its deck and every deckhouse and hatch", () => {
    const wrapper = mount(() => h(ShipPowerDrawing, () => h(ShipHull)));
    const { underDeck, onDeck } = SHIP_HULL;
    const shapes =
      underDeck.deckhouses.length +
      underDeck.hatches.length +
      onDeck.deckhouses.length +
      onDeck.hatches.length;

    expect(wrapper.get("svg").attributes("viewBox")).toBe("0 0 591 996");
    expect(wrapper.findAll("[transform^='translate']").length).toBeGreaterThanOrEqual(shapes + 4);
  });
});
