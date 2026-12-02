import i18n from "@/i18n";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import PvtGroupModes from "./PvtGroupModes.vue";

const mountInMock = (render: () => ReturnType<typeof h>) =>
  mount(() => h(MockProvider, null, { default: render }), { global: { plugins: [i18n] } });

describe("PvtGroupModes", () => {
  test("names each group, with a placeholder for its unknown mode", () => {
    const wrapper = mountInMock(() => h(PvtGroupModes));

    expect(wrapper.findAll("dt").map((dt) => dt.text())).toEqual(["FWD", "AFT", "Owners"]);
    expect(wrapper.findAll("dd [aria-label]")).toHaveLength(3);
  });
});
