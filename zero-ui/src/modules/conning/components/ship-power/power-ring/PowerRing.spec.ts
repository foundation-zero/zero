import i18n from "@/i18n";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import { POWER_RING, RING_COUPLING, RING_COUPLINGS } from "./power-ring.consts";
import PowerRing from "./PowerRing.vue";
import RingCoupling from "./RingCoupling.vue";
import RingCouplingStatus from "./RingCouplingStatus.vue";

const mountCoupling = (closed: boolean | undefined, orientation: "vertical" | "horizontal") =>
  mount(() =>
    h("svg", [
      h(DerivedValue, { value: closed }, () => h(RingCoupling, { x: 10, y: 20, orientation })),
    ]),
  );

describe("PowerRing", () => {
  test("draws every line of the ring", () => {
    const wrapper = mount(() => h("svg", [h(PowerRing)]));

    expect(wrapper.findAll("path").map((path) => path.attributes("d"))).toEqual(
      POWER_RING.lines.map((line) => line.path),
    );
  });
});

/** Where a ring line starts and ends, in the ring's units; its paths use only M, L, H, V and C. */
const getEnds = (path: string) => {
  const commands = path.match(/[MLHVC][^MLHVC]*/g) ?? [];
  let point = [0, 0];
  let start = point;
  commands.forEach((command, index) => {
    const numbers = command
      .slice(1)
      .trim()
      .split(/[\s,]+/)
      .map(Number);
    if (command[0] === "H") point = [numbers[0], point[1]];
    else if (command[0] === "V") point = [point[0], numbers[0]];
    else point = numbers.slice(-2);
    if (index === 0) start = point;
  });
  return [start, point];
};

/**
 * Where a coupling's leads meet the ring: the edges of its box, in the ring's units. One lying on
 * its side is the upright drawing turned a quarter clockwise, so its box runs the other way.
 */
const getCouplingEnds = ({ x, y, orientation }: (typeof RING_COUPLINGS)[number]) => {
  const [left, top] = [x - POWER_RING.x, y - POWER_RING.y];
  const { box, centre, height } = RING_COUPLING;
  return orientation === "vertical"
    ? [
        [left + centre, top + box.y],
        [left + centre, top + box.y + box.height],
      ]
    : [
        [left + height - box.y - box.height, top + centre],
        [left + height - box.y, top + centre],
      ];
};

describe("PowerRing's couplings", () => {
  const lineEnds = POWER_RING.lines.flatMap((line) => getEnds(line.path));

  test.each(RING_COUPLINGS.map((coupling) => [coupling.coupling, coupling]))(
    "breaks the ring off at the edges of the %s coupling's box",
    (_, coupling) => {
      getCouplingEnds(coupling).forEach(([x, y]) => {
        expect(lineEnds.some(([endX, endY]) => Math.hypot(endX - x, endY - y) < 0.01)).toBe(true);
      });
    },
  );

  test("runs no line of the ring into a coupling", () => {
    RING_COUPLINGS.forEach((coupling) => {
      const [[fromX, fromY], [toX, toY]] = getCouplingEnds(coupling);
      lineEnds.forEach(([x, y]) => {
        const inside =
          coupling.orientation === "vertical"
            ? Math.abs(x - fromX) < 1 && y > fromY + 0.01 && y < toY - 0.01
            : Math.abs(y - fromY) < 1 && x > fromX + 0.01 && x < toX - 0.01;
        expect(inside).toBe(false);
      });
    });
  });
});

describe("RingCoupling", () => {
  test.each([
    [true, "closed", 3],
    [false, "open", 3],
    [undefined, "unknown", 2],
  ])("draws a coupling whose value is %s as %s, with %i lines", (closed, state, lines) => {
    const wrapper = mountCoupling(closed, "vertical");

    expect(wrapper.get("g").attributes("data-state")).toBe(state);
    expect(wrapper.findAll("line")).toHaveLength(lines);
  });

  test("swings the blade aside when open", () => {
    const [closedBlade, openBlade] = [true, false].map((closed) =>
      mountCoupling(closed, "vertical").findAll("line")[2].attributes("x1"),
    );

    expect(Number(openBlade)).toBeGreaterThan(Number(closedBlade));
  });

  test("lies on its side across the bow and the stern", () => {
    expect(mountCoupling(true, "vertical").get("g").attributes("transform")).toBe(
      "translate(10 20)",
    );
    expect(mountCoupling(true, "horizontal").get("g").attributes("transform")).toMatch(
      /rotate\(90\)/,
    );
  });
});

describe("RingCouplingStatus", () => {
  test.each([
    [true, "Port amidships: closed"],
    [false, "Port amidships: open"],
    [undefined, "Port amidships: unknown"],
  ])("tells screen readers a coupling whose value is %s as %s", (closed, text) => {
    const wrapper = mount(
      () =>
        h("ul", [
          h(DerivedValue, { value: closed }, () => h(RingCouplingStatus, { coupling: "portMid" })),
        ]),
      { global: { plugins: [i18n] } },
    );

    expect(wrapper.get("li").text()).toBe(text);
  });
});
