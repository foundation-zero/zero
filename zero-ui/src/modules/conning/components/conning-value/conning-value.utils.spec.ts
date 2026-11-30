import { describe, expect, test } from "vitest";
import { formatConningValue, formatMissingValue, withUnit } from "./conning-value.utils";

describe("formatConningValue", () => {
  test("rounds to the given decimals", () => {
    expect(formatConningValue(0)(75.4)).toBe("75");
    expect(formatConningValue(1)(4)).toBe("4.0");
  });

  test("does not group thousands", () => {
    expect(formatConningValue(0)(1013)).toBe("1013");
  });

  test("shows no sign unless signed", () => {
    expect(formatConningValue(0)(26)).toBe("26");
    expect(formatConningValue(0)(-49)).toBe("-49");
  });

  test("shows the sign of a signed value, except for zero", () => {
    expect(formatConningValue(0, { signed: true })(26)).toBe("+26");
    expect(formatConningValue(0, { signed: true })(-49)).toBe("-49");
    expect(formatConningValue(0, { signed: true })(0)).toBe("0");
  });

  test("puts the unit after the value", () => {
    expect(formatConningValue(0, { signed: true, unit: "kW" })(26)).toBe("+26 kW");
  });
});

describe("withUnit", () => {
  test("separates the unit with a space", () => {
    expect(withUnit("1000", "A")).toBe("1000 A");
  });

  test("joins a percent sign to the value", () => {
    expect(withUnit("75", "% SOC")).toBe("75% SOC");
  });

  test("leaves a value without unit as it is", () => {
    expect(withUnit("12")).toBe("12");
  });
});

describe("formatMissingValue", () => {
  test("shows a dash with the unit", () => {
    expect(formatMissingValue("kW")).toBe("- kW");
    expect(formatMissingValue()).toBe("-");
  });
});
