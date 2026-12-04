import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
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
      "calc(26% - 0px)",
    ]);
    expect([fillOf("horizontal").left, fillOf("horizontal").width]).toEqual([
      "calc(0% + 0px)",
      "calc(26% - 0px)",
    ]);
  });
});
