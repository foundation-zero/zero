import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import { BiminiLayer, BiminiOverlay } from "./bimini-view.consts";
import { createBiminiViewContext } from "./bimini-view.utils";
import BiminiViewBox from "./BiminiViewBox.vue";

const mountBox = () => {
  const context = createBiminiViewContext();
  const wrapper = mount(BiminiViewBox, {
    global: { plugins: [i18n], provide: { biminiViewContext: context } },
  });
  return { context, wrapper };
};

describe("BiminiViewBox", () => {
  beforeEach(() => localStorage.clear());

  it("lists the overlays and the layers, in the fixed order", () => {
    const { wrapper } = mountBox();

    expect(wrapper.get("h2").text()).toBe("Bimini view");
    expect(wrapper.findAll("[data-slot=bimini-overlay]").map((item) => item.text())).toEqual([
      "None",
      "Heat",
      "Flow",
      "Temp",
    ]);
    expect(wrapper.findAll("label").map((label) => label.text())).toEqual([
      "Show names",
      "Show values",
      "Groups",
      "Panel solar grid",
      "Panel heat pipes",
    ]);
  });

  it("selects an overlay and keeps it when it is clicked again", async () => {
    const { context, wrapper } = mountBox();
    const temperature = wrapper.findAll("[data-slot=bimini-overlay]")[3];

    await temperature.trigger("click");
    expect(context.overlay.value).toBe(BiminiOverlay.Temperature);

    await temperature.trigger("click");
    expect(context.overlay.value).toBe(BiminiOverlay.Temperature);
  });

  it("shows and hides a layer", async () => {
    const { context, wrapper } = mountBox();

    await wrapper.findAll("[role=switch]")[1].trigger("click");

    expect(context.isLayerVisible(BiminiLayer.Values)).toBe(true);
  });
});
