import { describe, expect, test } from "vitest";
import { PLACEHOLDER } from "./placeholder.consts";
import { isPlaceholder } from "./placeholder.utils";

describe("isPlaceholder", () => {
  test("is true for the placeholder", () => {
    expect(isPlaceholder(PLACEHOLDER)).toBe(true);
  });

  test.each([null, undefined, 0, "", "-"])("is false for %j", (value) => {
    expect(isPlaceholder(value)).toBe(false);
  });
});
