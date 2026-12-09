import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import { h } from "vue";
import {
  ConningCard,
  ConningCardSection,
  ConningCardSectionTitle,
  ConningCardTitle,
} from "../components/conning-card";

describe("provideRegion", () => {
  test("names a card by the title inside it", () => {
    const wrapper = mount(() => h(ConningCard, () => h(ConningCardTitle, () => "Speed")));

    const titleId = wrapper.get("h2").attributes("id");
    expect(titleId).toBeTruthy();
    expect(wrapper.get("section").attributes("aria-labelledby")).toBe(titleId);
  });

  test("names a section inside a card by its own title", () => {
    const wrapper = mount(() =>
      h(ConningCard, { size: "lg" }, () => [
        h(ConningCardTitle, () => "Energy"),
        h(ConningCardSection, () => h(ConningCardSectionTitle, () => "Batteries")),
      ]),
    );

    const [card, section] = wrapper.findAll("section");
    const cardTitleId = wrapper.get("h2").attributes("id");
    const sectionTitleId = wrapper.get("h3").attributes("id");
    expect(card.attributes("aria-labelledby")).toBe(cardTitleId);
    expect(section.attributes("aria-labelledby")).toBe(sectionTitleId);
    expect(cardTitleId).not.toBe(sectionTitleId);
  });
});
