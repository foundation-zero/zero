import { Bounds } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";
import PercentageEditor from "./PercentageEditor.vue";

const value = ref<number | undefined>();

vi.mock("@/modules/thrapp/mimics/providers", () => ({
  getFieldValue: () => value,
}));

vi.mock("@/modules/thrapp/mimics/editors", async () => ({
  ...(await vi.importActual("./editors.utils")),
  FieldEditor: {
    Number: {
      name: "NumberEditorStub",
      props: ["modelValue", "min", "max", "step", "formatOptions"],
      emits: ["update:modelValue"],
      template: "<div><slot /></div>",
    },
  },
}));

describe("percentage editing for flow ratios", () => {
  beforeEach(() => {
    value.value = undefined;
  });

  it.each([
    { ratio: 0, percentage: 0 },
    { ratio: 0.3, percentage: 30 },
    { ratio: 1, percentage: 100 },
  ])("displays $ratio as $percentage percent", ({ ratio, percentage }) => {
    value.value = ratio;
    const wrapper = mount(PercentageEditor);

    expect(wrapper.findComponent({ name: "NumberEditorStub" }).props("modelValue")).toBe(
      percentage,
    );
  });

  it("stores the edited percentage as a ratio", async () => {
    value.value = 0.3;
    const wrapper = mount(PercentageEditor);

    wrapper.findComponent({ name: "NumberEditorStub" }).vm.$emit("update:modelValue", 45);
    await wrapper.vm.$nextTick();

    expect(value.value).toBe(0.45);
  });

  it("formats in percent with whole steps", () => {
    const wrapper = mount(PercentageEditor);
    const editor = wrapper.findComponent({ name: "NumberEditorStub" });

    expect(editor.props("step")).toBe(1);
    expect(editor.props("formatOptions")).toEqual({ unit: "percent", style: "unit" });
  });
});

describe("percentage range from the Spec's bounds", () => {
  const range = (bounds?: Bounds) => {
    const editor = mount(PercentageEditor, {
      global: { provide: { FieldValueBounds: bounds } },
    }).findComponent({ name: "NumberEditorStub" });
    return { min: editor.props("min"), max: editor.props("max") };
  };

  it("starts a dutypoint at the pump's minimum dutypoint", () => {
    expect(range({ minimum: 0.1, maximum: 1 })).toEqual({ min: 10, max: 100 });
  });

  it("rounds a bound to hundredths of a percent", () => {
    expect(range({ minimum: 0.07 }).min).toBe(7);
  });

  it("starts an exclusive bound one step inside it", () => {
    expect(range({ exclusiveMinimum: 0, exclusiveMaximum: 1 })).toEqual({ min: 1, max: 99 });
  });

  it("leaves a value without bounds unbounded", () => {
    expect(range()).toEqual({ min: undefined, max: undefined });
  });
});
