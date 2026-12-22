import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { h, ref, SetupContext } from "vue";
import DhwHeatpump from "./DhwHeatpump.vue";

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
  return { __v_isRef: false, Duration: item, Flow: item, Temperature: item };
});

const unusedParameters = (savedOnDemand?: boolean, shownOnDemand?: boolean) => {
  onDemand.value = savedOnDemand;
  const wrapper = mount(DhwHeatpump, {
    global: { plugins: [i18n], provide: { DhwShownHeatpumpOnDemand: ref(shownOnDemand) } },
  });

  return wrapper
    .findAll("[data-slot=parameters-group][data-unused] [data-parameter]")
    .map((item) => item.attributes("data-parameter"));
};

describe("DhwHeatpump", () => {
  it("marks the sequential boosting parameters as unused with heatpump on demand", () => {
    expect(unusedParameters(true)).toEqual([
      "heatpumpBoostingStart",
      "heatpumpBoostingTarget",
      "heatpumpStartupGrace",
    ]);
  });

  it("marks nothing as unused in sequential mode", () => {
    expect(unusedParameters(false)).toEqual([]);
  });

  it("names the sequential group only while it is unused", () => {
    onDemand.value = true;
    expect(mount(DhwHeatpump, { global: { plugins: [i18n] } }).text()).toContain("Sequential");

    onDemand.value = false;
    expect(mount(DhwHeatpump, { global: { plugins: [i18n] } }).text()).not.toContain("Sequential");
  });

  it("follows the mode the selector shows while its change is being saved", () => {
    expect(unusedParameters(false, true)).toEqual([
      "heatpumpBoostingStart",
      "heatpumpBoostingTarget",
      "heatpumpStartupGrace",
    ]);
    expect(unusedParameters(true, false)).toEqual([]);
  });

  it("marks nothing as unused while the mode is unknown", () => {
    expect(unusedParameters()).toEqual([]);
  });
});
