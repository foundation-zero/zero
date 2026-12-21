import i18n from "@/i18n";
import { PcsMode } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import PcsModeBadge from "./PcsModeBadge.vue";

const global = { plugins: [i18n] };
const pcs = ref<{ mode: { value: PcsMode } } | undefined>();

vi.mock("../../providers", () => ({
  getMimicDataProvider: () => ({ getSensorValue: () => pcs }),
}));

describe("PcsModeBadge", () => {
  beforeEach(() => {
    pcs.value = undefined;
  });

  it("shows the pod's mode", () => {
    pcs.value = { mode: { value: PcsMode.Sailing } };
    const wrapper = mount(PcsModeBadge, {
      global,
      props: { source: "thrustersPcsAft" as never },
    });

    expect(wrapper.text()).toContain("Sailing");
  });

  it("shows no badge before the pod's mode is known", () => {
    const wrapper = mount(PcsModeBadge, {
      global,
      props: { source: "thrustersPcsAft" as never },
    });

    expect(wrapper.text()).toBe("");
  });
});
