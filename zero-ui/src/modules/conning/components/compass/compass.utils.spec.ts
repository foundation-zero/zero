import { describe, expect, test } from "vitest";
import { getAngleBetween, getCompassPoint } from "./compass.utils";

describe("getCompassPoint", () => {
  test.each([
    [0, { x: 0, y: -10 }],
    [90, { x: 10, y: 0 }],
    [180, { x: 0, y: 10 }],
    [270, { x: -10, y: 0 }],
  ])("puts %d° clockwise from north", (angle, expected) => {
    const { x, y } = getCompassPoint(angle, 10);

    expect(x).toBeCloseTo(expected.x);
    expect(y).toBeCloseTo(expected.y);
  });
});

describe("getAngleBetween", () => {
  test.each([
    [340, 330, -10],
    [340, 350, 10],
    [350, 10, 20],
    [10, 350, -20],
    [340, 160, 180],
    [0, 0, 0],
  ])("turns from %d° to %d° by %d°", (from, to, expected) => {
    expect(getAngleBetween(from, to)).toBe(expected);
  });
});
