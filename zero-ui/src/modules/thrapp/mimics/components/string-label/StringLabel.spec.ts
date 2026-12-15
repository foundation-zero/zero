import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { StringLabelSize } from "./string-label.consts";
import StringLabel from "./StringLabel.vue";

describe("StringLabel", () => {
  it("shows the name without a dot when it has no colour", () => {
    const wrapper = mount(StringLabel, { slots: { default: "String 9" } });

    expect(wrapper.text()).toBe("String 9");
    expect(wrapper.find("[data-slot=string-label-dot]").exists()).toBe(false);
  });

  it("puts a dot in the string's colour before the name", () => {
    const wrapper = mount(StringLabel, { props: { colour: 3 }, slots: { default: "String 9" } });

    expect(wrapper.get("[data-slot=string-label-dot]").classes()).toContain("bg-string-3");
  });

  it("puts the value on the name's row in a compact label, and leaves out the others", () => {
    const wrapper = mount(StringLabel, {
      slots: { default: "String 9", value: "1.7 L/min", secondary: "1.2 kW" },
    });

    expect(wrapper.text()).toBe("String 91.7 L/min");
    expect(wrapper.classes()).not.toContain("flex-col");
  });

  it("stacks the value and the others below the name in a default label", () => {
    const wrapper = mount(StringLabel, {
      props: { size: StringLabelSize.Default },
      slots: { default: "String 6", value: "48 °C", secondary: "1.2 kW" },
    });

    expect(wrapper.text()).toBe("String 648 °C1.2 kW");
    expect(wrapper.classes()).toContain("flex-col");
  });
});
