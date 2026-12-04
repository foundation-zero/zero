import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import ShipPowerDrawing from "../ShipPowerDrawing.vue";
import { SHIP_HULL } from "./hull.consts";
import { getStripeRows } from "./hull.utils";
import ShipHull from "./ShipHull.vue";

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
