import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";
import { ref } from "vue";
import ModuleParametersChoice from "./ModuleParametersChoice.vue";

const mountChoice = (enabled?: boolean, { pending = false } = {}) => {
  const value = ref(enabled);
  const wrapper = mount(ModuleParametersChoice, {
    props: { offLabel: "Sequential", onLabel: "Heatpump on demand" },
    global: {
      provide: {
        FieldValue: value,
        ValueForm: { isPending: ref(pending), isEditable: ref(true) },
      },
    },
  });
  const option = (label: string) =>
    wrapper.findAll("button").find((button) => button.text() === label)!;

  return { value, option, wrapper };
};

describe("ModuleParametersChoice", () => {
  it("selects the option of the parameter's value", () => {
    const { option } = mountChoice(true);

    expect(option("Heatpump on demand").attributes("data-state")).toBe("on");
    expect(option("Sequential").attributes("data-state")).toBe("off");
  });

  it("enables the parameter when its on option is chosen", async () => {
    const { value, option } = mountChoice(false);

    await option("Heatpump on demand").trigger("click");

    expect(value.value).toBe(true);
  });

  it("reports the value it shows, from the start and on every change", async () => {
    const { value, wrapper } = mountChoice(false);

    value.value = true;
    await wrapper.vm.$nextTick();

    expect(wrapper.emitted("shown")).toEqual([[false], [true]]);
  });

  it("stays enabled while a choice is being saved, without taking another", async () => {
    const { value, option } = mountChoice(false, { pending: true });

    expect(option("Heatpump on demand").attributes("disabled")).toBeUndefined();
    await option("Heatpump on demand").trigger("click");

    expect(value.value).toBe(false);
  });

  it("keeps the value when the selected option is clicked again", async () => {
    const { value, option } = mountChoice(false);

    await option("Sequential").trigger("click");

    expect(value.value).toBe(false);
  });
});
