import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { h, ref, SetupContext } from "vue";
import DhwFillingParameters from "./DhwFillingParameters.vue";

const onDemand = ref<boolean>();

vi.mock("@/modules/thrapp/mimics/providers", () => ({
  getField: (_type: unknown, _module: string, field: string) => [_type, _module, field],
  getMimicDataProvider: () => ({ getParameter: () => onDemand }),
}));
vi.mock("../../../components/module-parameters/items", () => {
  const item = {
    props: ["source"],
    setup:
      (props: { source: string[] }, { slots }: SetupContext) =>
      () =>
        h("li", { "data-parameter": props.source[2] }, slots.default?.()),
  };
  return { __v_isRef: false, FlowControl: item, Level: item, Temperature: item };
});

const unusedParameters = (heatpumpOnDemand?: boolean) => {
  onDemand.value = heatpumpOnDemand;
  const wrapper = mount(DhwFillingParameters, { global: { plugins: [i18n] } });

  return wrapper
    .findAll("[data-slot=parameters-group][data-unused] [data-parameter]")
    .map((item) => item.attributes("data-parameter"));
};

describe("DhwFillingParameters", () => {
  it("marks the on demand filling temperatures as unused in sequential mode", () => {
    expect(unusedParameters(false)).toEqual([
      "onDemandFillPauseTemperature",
      "onDemandFillResumeTemperature",
    ]);
  });

  it("marks nothing as unused with heatpump on demand", () => {
    expect(unusedParameters(true)).toEqual([]);
  });

  it("marks nothing as unused while the mode is unknown", () => {
    expect(unusedParameters()).toEqual([]);
  });
});
