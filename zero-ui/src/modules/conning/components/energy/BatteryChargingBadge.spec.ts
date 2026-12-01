import i18n from "@/i18n";
import { provideFieldValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { defineComponent, h, ref } from "vue";
import BatteryChargingBadge from "./BatteryChargingBadge.vue";
import type { BatteryChargingState } from "./energy.types";

const mountWithState = (state: BatteryChargingState | undefined) =>
  mount(
    defineComponent({
      setup() {
        provideFieldValue(ref(state));
        return () => h(BatteryChargingBadge);
      },
    }),
    { global: { plugins: [i18n] } },
  );

describe("BatteryChargingBadge", () => {
  test("names the state of the batteries", () => {
    const wrapper = mountWithState("charging");

    expect(wrapper.text()).toBe("Charging");
    expect(wrapper.find("svg").exists()).toBe(true);
  });

  test("shows a placeholder while the state is unknown", () => {
    const wrapper = mountWithState(undefined);

    expect(wrapper.get("[aria-label]").attributes("aria-label")).toBe("Placeholder");
  });
});
