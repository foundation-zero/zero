import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { h, ref } from "vue";
import { BATTERY_BANKS } from "./battery-bank";
import { SHIP_POWER } from "./ship-power.consts";
import { getShipPowerScale, toSvgPoints } from "./ship-power.utils";
import ShipPower from "./ShipPower.vue";
import ShipPowerLine from "./ShipPowerLine.vue";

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

/** jsdom rounds a transform to six significant digits and leaves out a zero y offset. */
const TRANSFORM = /^translate\((-?[\d.]+)px(?:, (-?[\d.]+)px)?\) scale\((-?[\d.]+)\)$/;

const translateAndScale = (style: CSSStyleDeclaration) => {
  expect(style.transform).toMatch(TRANSFORM);
  const [, x, y = "0", scale] = TRANSFORM.exec(style.transform)!;
  return { x: Number(x), y: Number(y), scale: Number(scale) };
};

describe("ShipPower", () => {
  test("lays the widget out at the design's size and scales it to fit the space, centred", () => {
    const scale = 976 / SHIP_POWER.height;
    const style = mountInSpace(828, 976).get("span").element.parentElement!.style;

    expect([style.width, style.height]).toEqual(["591px", "996px"]);
    const transform = translateAndScale(style);
    expect(transform.x).toBeCloseTo((828 - SHIP_POWER.width * scale) / 2, 2);
    expect(transform.y).toBe(0);
    expect(transform.scale).toBeCloseTo(scale, 4);
  });

  test("centres the widget vertically in a narrow space", () => {
    const style = mountInSpace(295.5, 2000).get("span").element.parentElement!.style;

    expect(translateAndScale(style)).toEqual({ x: 0, y: (2000 - 498) / 2, scale: 0.5 });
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

/** A battery bank's card is as tall as its content: 232 in the design. */
const BANK_CARD_HEIGHT = 232;

describe("ShipPowerLine", () => {
  test("dashes a line through its points and ends it in a dot", () => {
    const points = [
      [0, 10],
      [0, 0],
      [20, 0],
    ] as const;
    const wrapper = mount(() => h("svg", [h(ShipPowerLine, { points })]));

    expect(wrapper.get("polyline").attributes("points")).toBe(toSvgPoints(points));
    expect(wrapper.get("polyline").attributes("stroke-dasharray")).toBeDefined();
    expect(wrapper.get("circle").attributes()).toMatchObject({ cx: "20", cy: "0" });
  });

  test("ends a line that joins another without a dot", () => {
    const wrapper = mount(() =>
      h("svg", [
        h(ShipPowerLine, {
          points: [
            [0, 0],
            [10, 0],
          ],
          joins: true,
        }),
      ]),
    );

    expect(wrapper.find("circle").exists()).toBe(false);
  });

  test.each(
    BATTERY_BANKS.flatMap((bank) =>
      bank.joins === undefined ? [] : [[bank.bank, bank.joins, bank.line] as const],
    ),
  )("ends bank %i's line on a corner of bank %i's", (_, joins, line) => {
    const joined = BATTERY_BANKS.find((bank) => bank.bank === joins)!;

    expect(joined.line).toContainEqual(line[line.length - 1]);
  });

  test.each(BATTERY_BANKS.map((bank) => [bank.bank, bank]))(
    "starts bank %i's line beside its card",
    (_, { y, line: [[, start]] }) => {
      expect(start).toBeGreaterThan(y);
      expect(start).toBeLessThan(y + BANK_CARD_HEIGHT);
    },
  );
});
