import { describe, expect, test } from "vitest";
import { getCompassPoint } from "./compass.utils";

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
