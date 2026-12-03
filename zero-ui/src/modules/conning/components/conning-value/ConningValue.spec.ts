import i18n from "@/i18n";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { computed, h } from "vue";
import ConningDemoProvider from "../demo-provider/ConningDemoProvider.vue";
import { GAUGE_SOURCES } from "../gauge";
import ConningValue from "./ConningValue.vue";

const demo = vi.hoisted(() => ({ on: false }));
vi.mock("@common/lib/demo", () => ({ useDemoMode: () => computed(() => demo.on) }));

const mountValue = (value: number | undefined) =>
  mount(
    () =>
      h(ConningDemoProvider, () =>
        h(ConningValue, { value, demo: GAUGE_SOURCES.heel }, () => h(FieldRenderer.Degree)),
      ),
    { global: { plugins: [i18n] } },
  );

describe("ConningValue", () => {
  test("shows the live value", () => {
    demo.on = false;

    expect(mountValue(12).text()).toBe("12°");
  });

  test("shows the demo value in demo mode instead", () => {
    demo.on = true;

    expect(mountValue(12).text()).not.toBe("12°");
    expect(mountValue(12).text()).toMatch(/^-?\d+°$/);
  });
});
