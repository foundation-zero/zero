import i18n from "@/i18n";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { h, SetupContext } from "vue";
import { ModuleField } from "../../providers";
import ExchangeCircuitPartial from "./ExchangeCircuitPartial.vue";

// Partial: the mimic data the tooltip context loads builds its fields with the real providers.
vi.mock("../../providers", async (importOriginal) => ({
  ...(await importOriginal<object>()),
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
vi.mock("@/modules/common/components/info-tooltip", () => ({
  SimpleInfoTooltip: {
    props: ["description"],
    setup: (props: { description: string }) => () =>
      h("i", { "data-description": props.description }),
  },
}));
vi.mock("../../renderers", () => {
  const empty = { setup: () => () => null };
  return { FieldRenderer: { Auto: empty, Number: empty, Source: empty } };
});

const mountPartial = (props: {
  inverted?: boolean;
  showFlow?: boolean;
  heatDescription?: string;
}) =>
  mount(ExchangeCircuitPartial, {
    props: {
      source: [
        "",
        "pcm",
        "pcmFreshwaterHeat",
      ] as unknown as ModuleField<SensorComponentType.HeatTransferDevice>,
      ...props,
    },
    global: { plugins: [i18n] },
  });

const fields = (props: Parameters<typeof mountPartial>[0]) =>
  mountPartial(props)
    .findAll("[data-field]")
    .map((item) => item.attributes("data-field"));

const heatDescription = (props: Parameters<typeof mountPartial>[0]) =>
  mountPartial(props).get("[data-description]").attributes("data-description");

const temperatureFields = (inverted?: boolean) => {
  const wrapper = mountPartial({ inverted });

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

  it("shows the flow unless told otherwise", () => {
    expect(fields({})).toContain("flow");
    expect(fields({ showFlow: false })).not.toContain("flow");
  });

  it("explains the heat with its formula unless given a description", () => {
    expect(heatDescription({})).toBe("heatExchange");
    expect(heatDescription({ heatDescription: "pcmFreshwaterHeat" })).toBe("pcmFreshwaterHeat");
  });
});
