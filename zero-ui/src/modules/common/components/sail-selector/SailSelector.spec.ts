import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h, ref, type VNodeChild } from "vue";
import SailSelector from "./SailSelector.vue";
import SailSelectorGroup from "./SailSelectorGroup.vue";
import SailSelectorItem from "./SailSelectorItem.vue";
import SailSelectorPosition from "./SailSelectorPosition.vue";
import type { SailSelectorVariant } from "./sail-selector.types";

const mountSelector = (variant: SailSelectorVariant, item: () => VNodeChild) =>
  mount(() =>
    h(SailSelector, { variant }, () => h(SailSelectorGroup, () => h(SailSelectorPosition, item))),
  );

describe("SailSelector", () => {
  test("shows a read-only sail as a chip that says whether it is set", () => {
    const wrapper = mountSelector("compact", () => [
      h(SailSelectorItem, { modelValue: true, readonly: true }, () => "R1"),
      h(SailSelectorItem, { modelValue: false, readonly: true }, () => "R2"),
    ]);

    const [set, unset] = wrapper.findAll("span[data-state]");
    expect(wrapper.find("button").exists()).toBe(false);
    expect(set.attributes()).toMatchObject({ "data-state": "on", "aria-current": "true" });
    expect(unset.attributes("data-state")).toBe("off");
    expect(unset.attributes("aria-current")).toBeUndefined();
  });

  test("tells its parts the variant", () => {
    const wrapper = mountSelector("compact", () => []);

    expect(wrapper.get("[data-slot=sail-selector-group]").attributes("data-variant")).toBe(
      "compact",
    );
    expect(wrapper.get("[data-slot=sail-selector-position]").classes()).toContain("flex-wrap");
  });

  test("lets a sail be picked by default", async () => {
    const picked = ref(false);
    const wrapper = mountSelector("default", () =>
      h(
        SailSelectorItem,
        {
          modelValue: picked.value,
          "onUpdate:modelValue": (value: boolean) => (picked.value = value),
        },
        () => "Blade",
      ),
    );

    await wrapper.get("button").trigger("click");

    expect(picked.value).toBe(true);
  });
});
