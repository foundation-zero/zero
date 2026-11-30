import { PLACEHOLDER } from "@common/components/placeholder";
import { describe, expect, test } from "vitest";
import type { MeasuredValue } from "../conning-value";
import { getLevelBarSegments } from "./level-bar.utils";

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

  test.each<MeasuredValue>([null, undefined, PLACEHOLDER])(
    "leaves the bar empty for %j",
    (level) => {
      expect(getLevelBarSegments(level, 0.15)).toEqual({ reserve: 0, fill: 0 });
    },
  );
});
