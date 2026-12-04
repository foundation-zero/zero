import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import WindConditions from "./WindConditions.vue";

vi.mock("vue-i18n", () => ({ useI18n: () => ({ t: (key: string) => key }) }));

describe("WindConditions", () => {
  it("shows the apparent wind angle and speed", () => {
    const wrapper = mount(WindConditions, { props: { awa: 95.4, aws: 12 } });

    expect(wrapper.text()).toContain("95°");
    expect(wrapper.text()).toContain("12 loads.components.awsSelector.unit");
  });

  it("shows a dash for a missing value, and a real 0 as 0", () => {
    const wrapper = mount(WindConditions, { props: { awa: 0 } });

    expect(wrapper.text()).toContain("0°");
    expect(wrapper.text()).toContain("– loads.components.awsSelector.unit");
  });
});
