import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it } from "vitest";
import { h, nextTick } from "vue";
import { HeatingState } from "..";
import { BIMINI_VIEW_STORAGE_KEY, BiminiLayer, BiminiOverlay } from "./bimini-view.consts";
import { StringReading } from "./bimini-view.types";
import {
  createBiminiViewContext,
  levelOf,
  overlayLevels,
  provideBiminiViewContext,
  useBiminiViewContext,
} from "./bimini-view.utils";

describe("createBiminiViewContext", () => {
  beforeEach(() => localStorage.clear());

  it("shows the names, cells and heat pipes without an overlay by default", () => {
    const { overlay, isLayerVisible } = createBiminiViewContext();

    expect(overlay.value).toBe(BiminiOverlay.None);
    expect(Object.values(BiminiLayer).filter(isLayerVisible)).toEqual([
      BiminiLayer.Names,
      BiminiLayer.SolarGrid,
      BiminiLayer.HeatPipes,
    ]);
  });

  it("keeps the overlay and the layers between visits", async () => {
    const first = createBiminiViewContext();
    first.overlay.value = BiminiOverlay.Flow;
    first.setLayer(BiminiLayer.Values, true);
    await nextTick();

    const second = createBiminiViewContext();

    expect(second.overlay.value).toBe(BiminiOverlay.Flow);
    expect(second.isLayerVisible(BiminiLayer.Values)).toBe(true);
  });

  it("gives a layer missing from an older stored view its default", () => {
    localStorage.setItem(
      BIMINI_VIEW_STORAGE_KEY,
      JSON.stringify({ overlay: BiminiOverlay.Heat, layers: { [BiminiLayer.Names]: false } }),
    );

    const { overlay, isLayerVisible } = createBiminiViewContext();

    expect(overlay.value).toBe(BiminiOverlay.Heat);
    expect(isLayerVisible(BiminiLayer.Names)).toBe(false);
    expect(isLayerVisible(BiminiLayer.HeatPipes)).toBe(true);
  });

  it("falls back to the defaults for a damaged stored view", () => {
    localStorage.setItem(BIMINI_VIEW_STORAGE_KEY, JSON.stringify({ overlay: "Sunlight" }));

    expect(createBiminiViewContext().overlay.value).toBe(BiminiOverlay.None);

    localStorage.setItem(BIMINI_VIEW_STORAGE_KEY, "null");

    expect(createBiminiViewContext().isLayerVisible(BiminiLayer.Names)).toBe(true);
  });

  it("falls back to the default for a stored layer that is not on or off", () => {
    localStorage.setItem(
      BIMINI_VIEW_STORAGE_KEY,
      JSON.stringify({ layers: { [BiminiLayer.Values]: "false", [BiminiLayer.Names]: null } }),
    );

    const { isLayerVisible } = createBiminiViewContext();

    expect(isLayerVisible(BiminiLayer.Values)).toBe(false);
    expect(isLayerVisible(BiminiLayer.Names)).toBe(true);
  });
});

describe("useBiminiViewContext", () => {
  it("returns the provided context", () => {
    const context = createBiminiViewContext();
    let used: unknown;
    mount({
      setup() {
        provideBiminiViewContext(context);
        return () =>
          h({
            setup() {
              used = useBiminiViewContext();
              return () => null;
            },
          });
      },
    });

    expect(used).toBe(context);
  });

  it("throws without a provided context", () => {
    expect(() =>
      mount({
        setup() {
          useBiminiViewContext();
          return () => null;
        },
      }),
    ).toThrow("BiminiViewContext not provided");
  });
});

describe("levelOf", () => {
  it("puts a share in its third of the scale, clamped to it", () => {
    expect([-1, 0, 0.33, 0.34, 0.66, 0.67, 1, 2].map(levelOf)).toEqual([
      HeatingState.HeatingLow,
      HeatingState.HeatingLow,
      HeatingState.HeatingLow,
      HeatingState.HeatingMedium,
      HeatingState.HeatingMedium,
      HeatingState.HeatingHigh,
      HeatingState.HeatingHigh,
      HeatingState.HeatingHigh,
    ]);
  });
});

describe("overlayLevels", () => {
  const readings: StringReading[] = [
    { field: "pvt:aft-string-1.1", heat: 100, peakHeat: 1000, flow: 1, temperature: 30 },
    { field: "pvt:aft-string-1.2", heat: 500, peakHeat: 1000, flow: 2, temperature: 40 },
    { field: "pvt:aft-string-2.1", heat: 900, peakHeat: 1000, flow: 3, temperature: 50 },
    { field: "pvt:aft-string-2.2", peakHeat: 1000 },
  ];

  it("gives no levels without an overlay", () => {
    expect(overlayLevels(BiminiOverlay.None, readings)).toEqual({});
  });

  it("scales heat to the peak heat of each string", () => {
    expect(overlayLevels(BiminiOverlay.Heat, readings)).toEqual({
      "pvt:aft-string-1.1": HeatingState.HeatingLow,
      "pvt:aft-string-1.2": HeatingState.HeatingMedium,
      "pvt:aft-string-2.1": HeatingState.HeatingHigh,
    });
  });

  it("leaves every string low when the sun is down", () => {
    const night = readings.map((reading) => ({ ...reading, heat: 0 }));

    expect(Object.values(overlayLevels(BiminiOverlay.Heat, night))).toEqual(
      night.map(() => HeatingState.HeatingLow),
    );
  });

  it("scales flow and temperature between the lowest and the highest string", () => {
    const expected = {
      "pvt:aft-string-1.1": HeatingState.HeatingLow,
      "pvt:aft-string-1.2": HeatingState.HeatingMedium,
      "pvt:aft-string-2.1": HeatingState.HeatingHigh,
    };

    expect(overlayLevels(BiminiOverlay.Flow, readings)).toEqual(expected);
    expect(overlayLevels(BiminiOverlay.Temperature, readings)).toEqual(expected);
  });

  it("puts strings that all read the same in the middle", () => {
    const same = readings.map((reading) => ({ ...reading, flow: 2 }));

    expect(Object.values(overlayLevels(BiminiOverlay.Flow, same))).toEqual(
      same.map(() => HeatingState.HeatingMedium),
    );
  });
});
