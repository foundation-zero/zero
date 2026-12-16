import i18n from "@/i18n";
import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { PvtMode } from "@/modules/thrapp/types/thrs";
import { mount } from "@vue/test-utils";
import { describe, expect, test } from "vitest";
import PvtModePillRenderer from "./PvtModePillRenderer.vue";
import ThrusterModePillRenderer from "./ThrusterModePillRenderer.vue";

const global = { plugins: [i18n] };
const thrusterPill = (value?: ThrsControlPcsMode) =>
  mount(ThrusterModePillRenderer, { props: { value }, global }).get("span");
const pvtPill = (value?: PvtMode) =>
  mount(PvtModePillRenderer, { props: { value }, global }).get("span");

describe("ThrusterModePill", () => {
  test.each([
    [ThrsControlPcsMode.Regeneration, "Regeneration", "bg-attention"],
    [ThrsControlPcsMode.Maneuvering, "Maneuvering", "bg-cooling-medium"],
    [ThrsControlPcsMode.Off, "Off", "bg-disabled"],
  ])("shows %s as %s", (mode, label, tone) => {
    const pill = thrusterPill(mode);

    expect(pill.text()).toBe(label);
    expect(pill.classes()).toContain(tone);
  });

  test("shows a placeholder while the mode is unknown", () => {
    expect(thrusterPill().find("[aria-label]").exists()).toBe(true);
    expect(
      thrusterPill("HI_THRUST" as ThrsControlPcsMode)
        .find("[aria-label]")
        .exists(),
    ).toBe(true);
  });
});

describe("PvtModePill", () => {
  test.each([
    [PvtMode.Recovery, "Recovery", "bg-attention"],
    [PvtMode.Warmup, "Warmup", "bg-heating-low"],
    [PvtMode.Idle, "Idle", "bg-disabled"],
  ])("shows %s as %s", (mode, label, tone) => {
    const pill = pvtPill(mode);

    expect(pill.text()).toBe(label);
    expect(pill.classes()).toContain(tone);
  });

  test("shows a placeholder while the mode is unknown", () => {
    expect(pvtPill().find("[aria-label]").exists()).toBe(true);
    expect(
      pvtPill("cooling" as PvtMode)
        .find("[aria-label]")
        .exists(),
    ).toBe(true);
  });
});
