import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";
import { computed, ComputedRef } from "vue";
import { HeatingState } from "..";
import { BiminiOverlay, createBiminiViewContext } from "../bimini-view";
import { SolarPanelSize } from "../solar-panel";
import { BiminiString, MimicWithMiniMapProps } from "./mini-map.types";
import { getMiniMapLayout, toBiminiStringProps, useOverlayLevels } from "./mini-map.utils";

// Each string reads the heat, flow and temperature its source names. Partial: the mimic data the
// PVT string contexts come from builds its fields with the real providers.
vi.mock("../../providers", async (importOriginal) => ({
  ...(await importOriginal<object>()),
  getMimicDataProvider: () => ({
    getSensorValue: ([heat, flow, temperature]: number[]) =>
      computed(() => ({
        heat: { value: heat },
        flow: { value: flow },
        temperatureReturn: { value: temperature },
      })),
  }),
}));

describe("toBiminiStringProps", () => {
  const frame = { x: 0, y: 0, width: 10, height: 10 };
  const shape = {
    frame,
    panels: [
      { x: 0, y: 0 },
      { x: 0, y: 0, size: SolarPanelSize.Small },
    ],
  };
  const strings: BiminiString[] = [
    { field: "pvt:aft-string-3", ...shape },
    { field: "pvt:aft-string-3", ...shape },
    { field: "pvt:aft-string-4", frame, panels: [{ x: 0, y: 0 }] },
  ];

  it("gives each shape the peak heat of its whole string", () => {
    const [left, right, single] = toBiminiStringProps(strings);
    const shapePeak = 360 + (360 * 14) / 27;
    expect(left.peakHeat).toBeCloseTo(2 * shapePeak);
    expect(right.peakHeat).toBeCloseTo(2 * shapePeak);
    expect(single.peakHeat).toBe(360);
  });
});

// A wide diagram and a map that is drawn at twice its own size.
const props: MimicWithMiniMapProps = {
  diagram: { x: -20, y: -20, width: 1000, height: 500 },
  map: { x: 0, y: 0, width: 100, height: 200 },
  mapHeight: 400,
  gap: 30,
};

describe("getMiniMapLayout", () => {
  it("puts the map left of the diagram, both centred vertically", () => {
    expect(getMiniMapLayout(props, false)).toEqual({
      width: 1230,
      height: 500,
      map: { x: 0, y: 50, width: 200, height: 400 },
      diagram: { x: 230, y: 0, width: 1000, height: 500 },
    });
  });

  it("puts the map above the diagram, both centred horizontally", () => {
    expect(getMiniMapLayout(props, true)).toEqual({
      width: 1000,
      height: 930,
      map: { x: 400, y: 0, width: 200, height: 400 },
      diagram: { x: 0, y: 430, width: 1000, height: 500 },
    });
  });

  it("centres the diagram on a map that is taller or wider than it", () => {
    const small = { ...props, diagram: { x: 0, y: 0, width: 100, height: 300 } };
    expect(getMiniMapLayout(small, false).diagram).toEqual({
      x: 230,
      y: 50,
      width: 100,
      height: 300,
    });
    expect(getMiniMapLayout(small, true).diagram).toEqual({
      x: 50,
      y: 430,
      width: 100,
      height: 300,
    });
  });

  it("leaves 40 units between them by default", () => {
    const { gap: _, ...withoutGap } = props;
    expect(getMiniMapLayout(withoutGap, false).diagram.x).toBe(240);
  });
});

describe("useOverlayLevels", () => {
  const frame = { x: 0, y: 0, width: 10, height: 10 };
  const reading = (heat: number, flow: number, temperature: number) => ({
    source: [heat, flow, temperature],
  });
  const strings = [
    { field: "pvt:aft-string-1.1", frame, panels: [{ x: 0, y: 0 }], ...reading(36, 1, 30) },
    { field: "pvt:aft-string-1.2", frame, panels: [{ x: 0, y: 0 }], ...reading(180, 2, 40) },
    { field: "pvt:aft-string-2.1", frame, panels: [{ x: 0, y: 0 }], ...reading(324, 3, 50) },
  ] as unknown as ReturnType<typeof toBiminiStringProps>;

  const levelsFor = (overlay: BiminiOverlay) => {
    const context = createBiminiViewContext();
    context.overlay.value = overlay;
    let levels: ComputedRef | undefined;
    mount(
      {
        setup() {
          levels = useOverlayLevels(strings.map((string) => ({ ...string, peakHeat: 360 })));
          return () => null;
        },
      },
      { global: { provide: { biminiViewContext: context } } },
    );
    return levels?.value;
  };

  it("puts each string on the heat scale of the overlay, from its live readings", () => {
    const expected = {
      "pvt:aft-string-1.1": HeatingState.HeatingLow,
      "pvt:aft-string-1.2": HeatingState.HeatingMedium,
      "pvt:aft-string-2.1": HeatingState.HeatingHigh,
    };

    expect(levelsFor(BiminiOverlay.Heat)).toEqual(expected);
    expect(levelsFor(BiminiOverlay.Flow)).toEqual(expected);
    expect(levelsFor(BiminiOverlay.Temperature)).toEqual(expected);
    expect(levelsFor(BiminiOverlay.None)).toEqual({});
  });
});
