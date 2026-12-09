import { afterEach, describe, expect, test, vi } from "vitest";
import { effectScope, nextTick, ref } from "vue";
import { getAngleBetween, getCompassPoint, useAnimatedAngle } from "./compass.utils";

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
    [180, -179, 1],
    [-179, 180, -1],
  ])("turns from %d° to %d° by %d°", (from, to, expected) => {
    expect(getAngleBetween(from, to)).toBe(expected);
  });
});

describe("useAnimatedAngle", () => {
  afterEach(() => vi.useRealTimers());

  test("shows the first angle at once, then turns the short way round to the next", async () => {
    vi.useFakeTimers({ toFake: ["requestAnimationFrame", "performance", "Date"] });
    const angle = ref<number | undefined>(350);
    const scope = effectScope();
    const turned = scope.run(() => useAnimatedAngle(() => angle.value))!;

    expect(turned.value).toBe(350);

    angle.value = 10;
    await nextTick();
    await vi.advanceTimersByTimeAsync(1100);

    // 20° on from 350°, not 340° back.
    expect(turned.value).toBeCloseTo(370);
    scope.stop();
  });

  test("is unknown while the angle is", () => {
    const scope = effectScope();
    const turned = scope.run(() => useAnimatedAngle(() => undefined))!;

    expect(turned.value).toBeUndefined();
    scope.stop();
  });
});
