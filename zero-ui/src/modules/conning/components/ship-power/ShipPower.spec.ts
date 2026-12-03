import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { h, ref } from "vue";
import { SHIP_HULL, SHIP_POWER } from "./ship-power.consts";
import { getShipPowerScale, getStripeRows } from "./ship-power.utils";
import ShipHull from "./ShipHull.vue";
import ShipPower from "./ShipPower.vue";
import ShipPowerDrawing from "./ShipPowerDrawing.vue";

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

describe("getStripeRows", () => {
  test("runs a stripe every gap, starting a unit in", () => {
    expect(getStripeRows(16, 4)).toEqual([1, 5, 9, 13]);
  });
});

describe("ShipHull", () => {
  const drawnPaths = () =>
    mount(() => h(ShipPowerDrawing, () => h(ShipHull)))
      .findAll("path")
      .map((path) => path.attributes("d"));

  test("draws the hull, its deck, the deck's edge, the stern and the helm", () => {
    const { body, deck, deckEdge, stern, helm } = SHIP_HULL;

    expect(drawnPaths()).toEqual(
      expect.arrayContaining([
        body.path,
        deck.path,
        deckEdge.path,
        stern.path,
        helm.console,
        helm.seat,
        helm.seatLines,
      ]),
    );
  });

  test("draws every deckhouse and hatch, those under the deck before the deck", () => {
    const { underDeck, onDeck, deck } = SHIP_HULL;
    const paths = drawnPaths();
    const deckAt = paths.indexOf(deck.path);
    const at = (shape: { path: string }) => paths.indexOf(shape.path);

    for (const shape of [...underDeck.deckhouses, ...underDeck.hatches]) {
      expect(at(shape)).toBeGreaterThanOrEqual(0);
      expect(at(shape)).toBeLessThan(deckAt);
    }
    for (const shape of [...onDeck.deckhouses, ...onDeck.hatches]) {
      expect(at(shape)).toBeGreaterThan(deckAt);
    }
  });
});
