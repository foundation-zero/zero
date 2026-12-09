import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import type { LevelBarFlow } from "./level-bar.types";
import LevelBar from "./LevelBar.vue";

describe("LevelBar", () => {
  test("turns a value into a level with its transform", () => {
    const wrapper = mount(LevelBar, {
      props: { level: 250e3, transform: (watts: number) => watts / 500e3 },
    });

    expect(wrapper.attributes("aria-valuenow")).toBe("50");
  });

  test("is no meter without a level", () => {
    const wrapper = mount(LevelBar, { props: { level: null } });

    expect(wrapper.attributes("role")).toBeUndefined();
  });

  test("keeps its segments at zero width while empty, so filling up moves too", () => {
    const wrapper = mount(LevelBar, { props: { level: null, reserve: 0.15 } });

    const segments = wrapper.findAll(".bg-linear-to-r");
    expect(segments).toHaveLength(2);
    expect((segments[0].element as HTMLElement).style.width).toBe("0%");
  });

  test("fills a vertical bar from the bottom, a horizontal one from the left", () => {
    const fillOf = (orientation: "horizontal" | "vertical") =>
      (
        mount(LevelBar, { props: { level: 0.26, orientation } }).findAll("div")[2]
          .element as HTMLElement
      ).style;

    expect([fillOf("vertical").bottom, fillOf("vertical").height]).toEqual([
      "calc(0% + 0px)",
      "calc(26% + 0px)",
    ]);
    expect([fillOf("horizontal").left, fillOf("horizontal").width]).toEqual([
      "calc(0% + 0px)",
      "calc(26% + 0px)",
    ]);
  });

  test("leaves a gap between the reserve and the fill", () => {
    const fill = (
      mount(LevelBar, { props: { level: 0.5, reserve: 0.25 } }).findAll("div")[2]
        .element as HTMLElement
    ).style;

    expect([fill.left, fill.width]).toEqual(["calc(25% + 2px)", "calc(25% - 2px)"]);
  });

  test("slides a sheen over the fill while charging or discharging, and none while idle", () => {
    const sheen = (flow?: LevelBarFlow) =>
      mount(LevelBar, { props: { level: 0.5, orientation: "vertical", flow } }).find(
        ".level-bar-sheen",
      );

    expect(sheen("charging").classes()).toEqual(
      expect.arrayContaining(["level-bar-sheen--vertical", "level-bar-sheen--charging"]),
    );
    expect(sheen("discharging").classes()).toContain("level-bar-sheen--discharging");
    expect(sheen("idle").exists()).toBe(false);
    expect(sheen().exists()).toBe(false);
  });
});
