import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import ThrusterInverter from "./ThrusterInverter.vue";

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
    [undefined, "idle"],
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
