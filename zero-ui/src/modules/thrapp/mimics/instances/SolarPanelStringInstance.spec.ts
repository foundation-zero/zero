import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { h, nextTick, SetupContext } from "vue";
import { HeatingState } from "../components";
import { BiminiLayer, BiminiOverlay, createBiminiViewContext } from "../components/bimini-view";
import { StringLabelSize } from "../components/string-label";
import SolarPanelStringInstance from "./SolarPanelStringInstance.vue";

vi.mock("../../components/tooltip", () => ({
  MimicTooltipTrigger: {
    setup:
      (_: unknown, { slots }: SetupContext) =>
      () =>
        slots.default?.(),
  },
}));
vi.mock("../providers", () => ({
  SensorValue: {
    props: ["source", "field"],
    setup:
      (props: { field: string }, { slots }: SetupContext) =>
      () =>
        h("b", { "data-field": props.field }, slots.default?.()),
  },
}));
vi.mock("../renderers", () => ({
  FieldRenderer: {
    Heat: { setup: () => () => "1.2 kW" },
    FlowRate: { setup: () => () => "2.6 L/min" },
    Temperature: { setup: () => () => "48 °C" },
  },
}));

const mountString = async ({
  overlay = BiminiOverlay.None as BiminiOverlay,
  layers = {} as Partial<Record<BiminiLayer, boolean>>,
  labelSize = StringLabelSize.Compact as StringLabelSize,
} = {}) => {
  const context = createBiminiViewContext();
  context.overlay.value = overlay;
  Object.entries(layers).forEach(([layer, visible]) =>
    context.setLayer(layer as BiminiLayer, visible),
  );

  const wrapper = mount(SolarPanelStringInstance, {
    props: {
      field: "pvt:aft-string-9",
      colour: 3,
      level: HeatingState.HeatingMedium,
      labelSize,
      frame: { x: 0, y: 0, width: 54, height: 36 },
      panels: [{ x: 0, y: 0 }],
      label: { x: 27, y: 18 },
      tooltip: { title: "PVT string 9", yardTag: "9" },
      source: [] as never,
      sensors: {},
      controls: {},
      parameters: {},
      custom: {},
      controllerState: {},
    },
    global: { plugins: [i18n], provide: { biminiViewContext: context } },
  });
  await nextTick();

  return { context, wrapper };
};

describe("SolarPanelStringInstance", () => {
  beforeEach(() => localStorage.clear());

  it("labels the string with its name only, by default", async () => {
    const { wrapper } = await mountString();

    expect(wrapper.get("[data-slot=string-label]").text()).toBe("String 9");
    expect(wrapper.find("[data-slot=string-label-dot]").exists()).toBe(false);
  });

  it("leaves out the label without names or values", async () => {
    const { wrapper } = await mountString({ layers: { [BiminiLayer.Names]: false } });

    expect(wrapper.find("[data-slot=string-label]").exists()).toBe(false);
  });

  it("shows the value of the overlay's metric, after a dot in the string's colour", async () => {
    const { wrapper } = await mountString({
      overlay: BiminiOverlay.Flow,
      layers: { [BiminiLayer.Values]: true },
    });

    expect(wrapper.get("[data-slot=string-label]").text()).toBe("String 92.6 L/min");
    expect(wrapper.get("[data-slot=string-label-dot]").classes()).toContain("bg-string-3");
  });

  it("leaves out the dot without the name", async () => {
    const { wrapper } = await mountString({
      overlay: BiminiOverlay.Flow,
      layers: { [BiminiLayer.Names]: false, [BiminiLayer.Values]: true },
    });

    expect(wrapper.get("[data-slot=string-label]").text()).toBe("2.6 L/min");
    expect(wrapper.find("[data-slot=string-label-dot]").exists()).toBe(false);
  });

  it("follows the primary value with the other two in a default label", async () => {
    const { wrapper } = await mountString({
      overlay: BiminiOverlay.Temperature,
      layers: { [BiminiLayer.Values]: true },
      labelSize: StringLabelSize.Default,
    });

    expect(wrapper.findAll("[data-field]").map((value) => value.attributes("data-field"))).toEqual([
      "temperatureReturn",
      "heat",
      "flow",
    ]);
  });

  it("follows the overlay when it changes", async () => {
    const { context, wrapper } = await mountString({ layers: { [BiminiLayer.Values]: true } });

    context.overlay.value = BiminiOverlay.Flow;
    await nextTick();

    expect(wrapper.get("[data-field]").attributes("data-field")).toBe("flow");
  });

  it("shows the heat without an overlay", async () => {
    const { wrapper } = await mountString({ layers: { [BiminiLayer.Values]: true } });

    expect(wrapper.get("[data-field]").attributes("data-field")).toBe("heat");
  });

  it("shades its panels and draws them as the layers say", async () => {
    const { wrapper } = await mountString({
      layers: { [BiminiLayer.SolarGrid]: false, [BiminiLayer.Groups]: true },
    });

    expect(wrapper.get("[data-slot=solar-panel-overlay]").classes()).toContain(
      "fill-heating-medium",
    );
    expect(wrapper.find("[data-slot=solar-panel-grid]").exists()).toBe(false);
    expect(wrapper.get("[data-slot=solar-panel-string-outline]").classes()).toContain(
      "fill-border-subtle/33",
    );
  });

  it("outlines the string in its colour while it is hovered", async () => {
    const { context, wrapper } = await mountString();
    const outline = () => wrapper.get("[data-slot=solar-panel-string-outline]");

    await wrapper.get("[data-slot=solar-panel-string]").trigger("pointerenter");
    expect(context.focusedString.value).toBe("pvt:aft-string-9");
    expect(outline().classes()).toContain("stroke-string-3");
    expect(wrapper.get("[data-slot=string-label-dot]").classes()).toContain("bg-string-3");

    await wrapper.get("[data-slot=solar-panel-string]").trigger("pointerleave");
    expect(context.focusedString.value).toBeUndefined();
    expect(outline().classes()).toContain("stroke-brand-dull");
  });
});
