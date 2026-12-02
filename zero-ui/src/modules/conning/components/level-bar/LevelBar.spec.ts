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
});
