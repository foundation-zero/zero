import { describe, expect, test } from "vitest";
import { clampToScale, getSectorPath } from "./gauge.utils";

describe("getSectorPath", () => {
  test("runs clockwise along the outer edge and back along the inner one", () => {
    // From south (180°) to west (270°), between radii 1 and 2.
    const path = getSectorPath(180, 270, 1, 2);
    const numbers = path.match(/-?[\d.e-]+/g)!.map(Number);

    expect(path).toMatch(/^M.* A2 2 0 0 1 .* L.* A1 1 0 0 0 .* Z$/);
    expect(numbers.slice(0, 2).map((n) => Math.round(n))).toEqual([0, 2]); // south, outer
    expect(numbers.slice(7, 9).map((n) => Math.round(n))).toEqual([-2, 0]); // west, outer
  });

  test("takes the long way round past half a circle", () => {
    expect(getSectorPath(45, 315, 1, 2)).toMatch(/A2 2 0 1 1 /);
  });
});

describe("clampToScale", () => {
  test("keeps a value between -max and max", () => {
    expect(clampToScale(12, 45)).toBe(12);
    expect(clampToScale(-60, 45)).toBe(-45);
    expect(clampToScale(60, 45)).toBe(45);
  });
});
