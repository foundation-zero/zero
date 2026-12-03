import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import PropertyLabel from "./PropertyLabel.vue";
import PropertyLine from "./PropertyLine.vue";
import PropertyList from "./PropertyList.vue";
import PropertyValue from "./PropertyValue.vue";
import type { PropertyListVariant } from "./property-list.types";

const mountList = (variant?: PropertyListVariant) =>
  mount(() =>
    h(PropertyList, { variant }, () =>
      h(PropertyLine, () => h(PropertyLabel, () => "Time to full")),
    ),
  );

describe("PropertyList context", () => {
  test("outlines each line by default", () => {
    const wrapper = mountList();

    expect(wrapper.get("dl > div").classes()).toContain("border");
    expect(wrapper.get("dt").classes()).toContain("text-muted-foreground");
  });

  test("tells its lines and labels it is filled", () => {
    const wrapper = mountList("filled");

    expect(wrapper.get("dl").classes()).toContain("bg-dull");
    expect(wrapper.get("dl > div").classes()).toContain("h-7");
    expect(wrapper.get("dt").classes()).toContain("text-foreground");
  });

  test("tells its lines and values they are large", () => {
    const wrapper = mount(() =>
      h(PropertyList, { size: "lg" }, () =>
        h(PropertyLine, () => [
          h(PropertyLabel, () => "S.W. Temp."),
          h(PropertyValue, () => "11 °C"),
        ]),
      ),
    );

    expect(wrapper.get("dl > div").classes()).toEqual(expect.arrayContaining(["h-8", "text-base"]));
    expect(wrapper.get("dd").classes()).toContain("font-semibold");
  });
});
