import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { describe, expect, test } from "vitest";
import { getPropellerHalfTurn, getThrusterLevel, toThrusterMode } from "./thruster.utils";

describe("getThrusterLevel", () => {
  test("is the power used or regenerated as a share of the most, at most full", () => {
    expect(getThrusterLevel(100e3, 400e3)).toBe(0.25);
    expect(getThrusterLevel(-100e3, 400e3)).toBe(0.25);
    expect(getThrusterLevel(500e3, 400e3)).toBe(1);
    expect(getThrusterLevel(undefined, 400e3)).toBe(0);
  });
});

describe("getPropellerHalfTurn", () => {
  test("is shorter the more power, in five steps, and none without power", () => {
    expect(getPropellerHalfTurn(0)).toBeUndefined();
    expect(getPropellerHalfTurn(0.1)).toBe(1.2);
    expect(getPropellerHalfTurn(0.25)).toBe(0.85);
    expect(getPropellerHalfTurn(0.5)).toBe(0.6);
    expect(getPropellerHalfTurn(1)).toBe(0.3);
  });
});

describe("toThrusterMode", () => {
  test("accepts only a thruster's own modes", () => {
    expect(toThrusterMode(ThrsControlPcsMode.Regeneration)).toBe(ThrsControlPcsMode.Regeneration);
    expect(toThrusterMode("toString")).toBeUndefined();
    expect(toThrusterMode(3)).toBeUndefined();
  });
});
