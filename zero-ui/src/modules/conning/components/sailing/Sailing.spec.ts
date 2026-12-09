import i18n from "@/i18n";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test, vi } from "vitest";
import { h, ref, type Component } from "vue";
import { isValue } from "./sailing.utils";
import SailSet from "./SailSet.vue";
import StationInCommand from "./StationInCommand.vue";
import WeatherConditions from "./WeatherConditions.vue";

const sail = (id: string, positionId: string, variantName: string) => ({
  id,
  positionId,
  variantName,
  name: variantName,
  abbreviation: variantName,
});

vi.mock("@urql/vue", async (original) => ({
  ...(await original<typeof import("@urql/vue")>()),
  useQuery: () => ({
    data: ref({
      sails: [
        sail("staysail", "fore-inner", "Staysail"),
        sail("blade", "fore-outer", "Blade"),
        sail("full-main", "main", "Full"),
        sail("main-reef1", "main", "R1"),
        sail("full-mizzen", "mizzen", "Full"),
        sail("mizzen-jib", "mizzen-fore", "Mz Jib"),
      ],
    }),
  }),
}));

const mountInMock = (component: Component) =>
  mount(() => h(MockProvider, null, () => h(component)), { global: { plugins: [i18n] } });

describe("SailSet", () => {
  test("lists each mast's sails a row per position, none set while unknown", () => {
    const wrapper = mountInMock(SailSet);

    expect(wrapper.findAll("h6").map((label) => label.text())).toEqual([
      "Headsail",
      "Main",
      "Mizzen",
    ]);
    expect(wrapper.findAll("[data-slot=sail-selector-position]").map((row) => row.text())).toEqual([
      "Blade",
      "Staysail",
      "FullR1",
      "Full",
      "Mz Jib",
    ]);
    expect(wrapper.find("[data-state=on]").exists()).toBe(false);
  });
});

describe("StationInCommand", () => {
  test("shows both stations, neither in command while unknown", () => {
    const wrapper = mountInMock(StationInCommand);

    expect(wrapper.findAll("[data-state]").map((station) => station.text())).toEqual([
      "Port",
      "Starboard",
    ]);
    expect(wrapper.find("[data-state=on]").exists()).toBe(false);
  });
});

describe("WeatherConditions", () => {
  test("lists the weather, none of it served yet", () => {
    const wrapper = mountInMock(WeatherConditions);

    expect(wrapper.findAll("dt").map((dt) => dt.text())).toEqual([
      "S.W. Temp.",
      "Barometric pressure",
      "Outside air temp.",
    ]);
    expect(wrapper.findAll("dd").every((dd) => dd.text().startsWith("-"))).toBe(true);
  });
});

describe("isValue", () => {
  test("matches a placeholder's value against a state", () => {
    expect(isValue("port", "port")).toBe(true);
    expect(isValue(undefined, "port")).toBe(false);
  });
});
