import i18n from "@/i18n";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import ThrusterInverter from "./ThrusterInverter.vue";
import ThrusterInverterStatus from "./ThrusterInverterStatus.vue";

const mountInverter = (active: boolean | undefined, side: "port" | "starboard") =>
  mount(() =>
    h("svg", [
      h(DerivedValue, { value: active }, () => h(ThrusterInverter, { x: 10, y: 20, side })),
    ]),
  ).get("g");

describe("ThrusterInverter", () => {
  test.each([
    [true, "active"],
    [false, "idle"],
    [undefined, "unknown"],
  ])("shows an inverter that runs: %s as %s", (active, state) => {
    expect(mountInverter(active, "port").attributes("data-state")).toBe(state);
  });

  test("mirrors an inverter to starboard", () => {
    expect(mountInverter(true, "port").attributes("transform")).toMatch(
      /^translate\(10 20\) scale\(1\.0\d+ /,
    );
    expect(mountInverter(true, "starboard").attributes("transform")).toMatch(
      /^translate\(45 20\) scale\(-1\.0\d+ /,
    );
  });
});

describe("ThrusterInverterStatus", () => {
  test.each([
    [true, "running"],
    [false, "idle"],
    [undefined, "unknown"],
  ])("tells screen readers whether an inverter runs: %s as %s", (active, words) => {
    const wrapper = mount(
      () =>
        h(DerivedValue, { value: active }, () =>
          h(ThrusterInverterStatus, { inverter: "=13.31-U101" }),
        ),
      { global: { plugins: [i18n] } },
    );

    expect(wrapper.text()).toBe(`=13.31-U101: ${words}`);
  });
});
