import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import HelmStations from "./HelmStations.vue";

const mountStations = (inCommand: unknown) =>
  mount(() => h("svg", [h(DerivedValue, { value: inCommand }, () => h(HelmStations))]));

const lit = (inCommand: unknown) =>
  mountStations(inCommand)
    .findAll("[data-station]")
    .filter((helm) => helm.attributes("data-in-command") === "true")
    .map((helm) => helm.attributes("data-station"));

describe("HelmStations", () => {
  test("draws the port helm left of the starboard one", () => {
    const [port, starboard] = mountStations("port")
      .findAll("[data-station]")
      .map((helm) => Number(helm.attributes("transform")?.match(/translate\(([\d.]+)/)?.[1]));

    expect(port).toBeLessThan(starboard);
  });

  test.each(["port", "starboard"])("lights the %s helm while it is in command", (station) => {
    expect(lit(station)).toEqual([station]);
  });

  test.each([undefined, "bridge"])("lights neither helm while the station is %s", (inCommand) => {
    expect(lit(inCommand)).toEqual([]);
  });
});
