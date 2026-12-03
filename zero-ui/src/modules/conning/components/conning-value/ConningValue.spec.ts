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
  // The heel's demo values lie within ±25°, so a live 90° can't be mistaken for one.
  test("shows the live value", () => {
    demo.on = false;

    expect(mountValue(90).text()).toBe("90°");
  });

  test("shows the demo value in demo mode instead", () => {
    demo.on = true;
    const [degrees] = mountValue(90).text().match(/-?\d+/) ?? [];

    expect(Math.abs(Number(degrees))).toBeLessThanOrEqual(25);
  });
});
