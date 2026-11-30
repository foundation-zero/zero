import { describe, expect, test } from "vitest";
import { getLevelBarLabelPosition, getLevelBarSegments } from "./level-bar.utils";

describe("getLevelBarSegments", () => {
  test("fills up to the level", () => {
    expect(getLevelBarSegments(0.4)).toEqual({ reserve: 0, fill: 40 });
  });

  test("splits the level at the reserve", () => {
    expect(getLevelBarSegments(0.75, 0.15)).toEqual({ reserve: 15, fill: 60 });
  });

  test("fills only the reserve while the level is below it", () => {
    expect(getLevelBarSegments(0.1, 0.15)).toEqual({ reserve: 10, fill: 0 });
  });

  test("keeps the level between empty and full", () => {
    expect(getLevelBarSegments(1.2)).toEqual({ reserve: 0, fill: 100 });
    expect(getLevelBarSegments(-0.2, 0.15)).toEqual({ reserve: 0, fill: 0 });
  });

  test.each([null, undefined])("leaves the bar empty for %j", (level) => {
    expect(getLevelBarSegments(level, 0.15)).toEqual({ reserve: 0, fill: 0 });
  });
});

describe("getLevelBarLabelPosition", () => {
  test("starts a label at its level", () => {
    expect(getLevelBarLabelPosition(0)).toEqual({ left: "0%" });
    expect(getLevelBarLabelPosition(0.15)).toEqual({ left: "15%" });
  });

  test("ends a label at the end of the bar", () => {
    expect(getLevelBarLabelPosition(1)).toEqual({ right: "0" });
  });

  test("keeps a label under the bar", () => {
    expect(getLevelBarLabelPosition(-0.5)).toEqual({ left: "0%" });
    expect(getLevelBarLabelPosition(1.5)).toEqual({ right: "0" });
  });
});
