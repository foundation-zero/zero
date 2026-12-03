import i18n from "@/i18n";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import PowerRing from "./PowerRing.vue";
import RingCoupling from "./RingCoupling.vue";
import RingCouplingStatus from "./RingCouplingStatus.vue";
import { POWER_RING } from "./power-ring.consts";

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
