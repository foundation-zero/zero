import { describe, expect, test } from "vitest";
import { getRelativeBearing } from "./navigation.utils";

describe("getRelativeBearing", () => {
  test.each([
    [330, 340, -10],
    [350, 340, 10],
    [10, 350, 20],
    [350, 10, -20],
    [160, 340, 180],
    [340, 340, 0],
  ])("puts a bearing of %d° at %d° from a heading of %d°", (bearing, heading, expected) => {
    expect(getRelativeBearing(bearing, heading)).toBe(expected);
  });

  test("is unknown while the bearing or the heading is", () => {
    expect(getRelativeBearing(undefined, 340)).toBeUndefined();
    expect(getRelativeBearing(330, undefined)).toBeUndefined();
  });
});
