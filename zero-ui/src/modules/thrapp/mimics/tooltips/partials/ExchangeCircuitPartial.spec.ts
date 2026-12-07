import i18n from "@/i18n";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { h, SetupContext } from "vue";
import { ModuleField } from "../../providers";
import ExchangeCircuitPartial from "./ExchangeCircuitPartial.vue";

vi.mock("../../providers", () => ({
  SensorValue: {
    props: ["source", "field"],
    setup:
      (props: { field: string }, { slots }: SetupContext) =>
      () =>
        h("div", { "data-field": props.field }, slots.default?.()),
  },
}));
vi.mock("@/modules/thrapp/components/tooltip-list", () => {
  const wrapper = {
    setup:
      (_: unknown, { slots }: SetupContext) =>
      () =>
        h("div", slots.default?.()),
  };
  return {
    TooltipListItem: wrapper,
    TooltipListItemTitle: wrapper,
    TooltipListItemValue: wrapper,
  };
});
vi.mock("../../renderers", () => {
  const empty = { setup: () => () => null };
  return { FieldRenderer: { Auto: empty, Number: empty, Source: empty } };
});

const temperatureFields = (inverted?: boolean) => {
  const wrapper = mount(ExchangeCircuitPartial, {
    props: {
      source: [
        "",
        "pcm",
        "pcmFreshwaterHeat",
      ] as unknown as ModuleField<SensorComponentType.HeatTransferDevice>,
      inverted,
    },
    global: { plugins: [i18n] },
  });

  return Object.fromEntries(
    ["Incoming temperature", "Outgoing temperature"].map((label) => [
      label,
      wrapper
        .findAll("[data-field]")
        .find((item) => item.text().includes(label))
        ?.attributes("data-field"),
    ]),
  );
};

describe("ExchangeCircuitPartial", () => {
  it("shows the supply as incoming and the return as outgoing", () => {
    expect(temperatureFields()).toEqual({
      "Incoming temperature": "temperatureSupply",
      "Outgoing temperature": "temperatureReturn",
    });
  });

  it("shows the return as incoming and the supply as outgoing when inverted", () => {
    expect(temperatureFields(true)).toEqual({
      "Incoming temperature": "temperatureReturn",
      "Outgoing temperature": "temperatureSupply",
    });
  });
});
