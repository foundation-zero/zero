import i18n from "@/i18n";
import { getField, SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h, ref } from "vue";
import { withDemo } from "../../lib/demo.utils";
import ConningDemoProvider from "./ConningDemoProvider.vue";

const placeholder = () => getField(SensorComponentType.Pcs, "thrusters", "placeholder");

const renderPower = (source: ReturnType<typeof placeholder>) =>
  h(SensorValue, { source }, () => h(FieldRenderer.Power, { formatOptions: {} }));

describe("ConningDemoProvider", () => {
  test("shows a source's demo value, the same wherever the source is used", () => {
    let calls = 0;
    const source = withDemo(placeholder(), () => {
      calls++;
      return ref(26_000);
    });

    const wrapper = mount(
      () => h(ConningDemoProvider, null, () => [renderPower(source), renderPower(source)]),
      { global: { plugins: [i18n] } },
    );

    expect(wrapper.text()).toBe("26kW26kW");
    expect(calls).toBe(1);
  });

  test("leaves a source without a demo value unknown", () => {
    const wrapper = mount(() => h(ConningDemoProvider, null, () => renderPower(placeholder())), {
      global: { plugins: [i18n] },
    });

    expect(wrapper.text()).toBe("-");
  });
});
