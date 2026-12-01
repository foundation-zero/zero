import { describe, expect, test } from "vitest";
import { formatScaleNumber, formatSignedPower } from "./energy.utils";

describe("formatScaleNumber", () => {
  test.each([
    [0.72, "0.72"],
    [4.8, "4.8"],
    [80, "80"],
    [9.6, "9.6"],
  ])("formats %d as %s", (value, expected) => {
    expect(formatScaleNumber(value)).toBe(expected);
  });
});

describe("formatSignedPower", () => {
  test.each([
    [26, "+26"],
    [-49, "-49"],
    [0, "0"],
  ])("formats %d as %s", (value, expected) => {
    expect(formatSignedPower(value)).toBe(expected);
  });
});
