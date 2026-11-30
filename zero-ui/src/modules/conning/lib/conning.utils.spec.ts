import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import {
  ConningPanel,
  ConningPanelSection,
  ConningPanelSectionTitle,
  ConningPanelTitle,
} from "../components/conning-panel";

describe("provideRegion", () => {
  test("names a panel by the title inside it", () => {
    const wrapper = mount(() => h(ConningPanel, () => h(ConningPanelTitle, () => "Energy")));

    const titleId = wrapper.get("h2").attributes("id");
    expect(titleId).toBeTruthy();
    expect(wrapper.get("section").attributes("aria-labelledby")).toBe(titleId);
  });

  test("names a section inside a panel by its own title", () => {
    const wrapper = mount(() =>
      h(ConningPanel, () => [
        h(ConningPanelTitle, () => "Energy"),
        h(ConningPanelSection, () => h(ConningPanelSectionTitle, () => "Batteries")),
      ]),
    );

    const [panel, section] = wrapper.findAll("section");
    const panelTitleId = wrapper.get("h2").attributes("id");
    const sectionTitleId = wrapper.get("h3").attributes("id");
    expect(panel.attributes("aria-labelledby")).toBe(panelTitleId);
    expect(section.attributes("aria-labelledby")).toBe(sectionTitleId);
    expect(panelTitleId).not.toBe(sectionTitleId);
  });
});
