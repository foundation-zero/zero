import { describe, expect, test } from "vitest";
import { formatScaleValue, formatSignedPower } from "./energy.utils";

describe("formatScaleValue", () => {
  test.each([
    [0.72, "MWh", "0.72 MWh"],
    [4.8, "MWh", "4.8 MWh"],
    [500, "kW", "500 kW"],
    [9.6, "kWh", "9.6 kWh"],
  ])("formats %d %s as %s", (value, unit, expected) => {
    expect(formatScaleValue(value, unit)).toBe(expected);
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
