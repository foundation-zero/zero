import i18n from "@/i18n";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { ref, SetupContext } from "vue";
import HeatPumpInstance from "./HeatPumpInstance.vue";

const heatPump = ref<{ compressorSpeed: { value: number | null } }>();

vi.mock("../../components/tooltip", () => ({
  MimicTooltipTrigger: {
    setup:
      (_: unknown, { slots }: SetupContext) =>
      () =>
        slots.default?.(),
  },
}));
vi.mock("../providers", () => ({
  getMimicDataProvider: () => ({
    getComponentState: () => undefined,
    getSensorValue: () => heatPump,
  }),
}));
vi.mock("../components/value-list", () => ({
  ValueList: { setup: () => () => null },
  ValueListDeltaTItem: {},
  ValueListHeatPowerItem: {},
  ValueListSeparator: {},
}));

const mountHeatPump = (compressorSpeed?: number | null) => {
  heatPump.value =
    compressorSpeed === undefined ? undefined : { compressorSpeed: { value: compressorSpeed } };

  return mount(HeatPumpInstance, {
    props: {
      field: "dhw:heat-pump",
      tooltip: { title: "Heat pump", yardTag: "50001035" },
      source: [] as never,
      sensors: { heatTransfer: [] as never },
      controls: { heatpump: [] as never },
      parameters: {} as never,
      custom: {} as never,
      controllerState: {} as never,
    },
    global: { plugins: [i18n] },
  });
};

describe("HeatPumpInstance", () => {
  it("shows active while the heat pump's compressor runs", () => {
    expect(mountHeatPump(40).text()).toContain("Active");
  });

  it("shows inactive while the compressor stands still, whatever is commanded", () => {
    expect(mountHeatPump(0).text()).toContain("Inactive");
  });

  it("shows inactive without a reading from the heat pump", () => {
    expect(mountHeatPump().text()).toContain("Inactive");
    expect(mountHeatPump(null).text()).toContain("Inactive");
  });
});
