import { useLocalStorage } from "@vueuse/core";
import { mapValues, maxBy, minBy } from "lodash";
import { computed, inject, provide } from "vue";
import { HeatingState, type HeatingLevel } from "..";
import {
  BIMINI_OVERLAYS,
  BIMINI_VIEW_STORAGE_KEY,
  BiminiLayer,
  BiminiOverlay,
} from "./bimini-view.consts";
import {
  BiminiViewContext,
  BiminiViewState,
  PvtStringField,
  StringReading,
} from "./bimini-view.types";

const CONTEXT_KEY = "biminiViewContext";

const DEFAULT_STATE: BiminiViewState = {
  overlay: BiminiOverlay.None,
  layers: {
    [BiminiLayer.Names]: true,
    [BiminiLayer.Values]: false,
    [BiminiLayer.Groups]: false,
    [BiminiLayer.SolarGrid]: true,
    [BiminiLayer.HeatPipes]: true,
  },
};

/** The bimini view, kept between visits like the view of the mimic. */
export function createBiminiViewContext(): BiminiViewContext {
  const state = useLocalStorage<BiminiViewState>(BIMINI_VIEW_STORAGE_KEY, DEFAULT_STATE, {
    // Older or damaged stored views keep what still applies and fall back to the defaults.
    mergeDefaults: (stored, defaults) => ({
      overlay: BIMINI_OVERLAYS.find((overlay) => overlay === stored?.overlay) ?? defaults.overlay,
      layers: mapValues(defaults.layers, (visible, layer) => {
        const storedVisible: unknown = stored?.layers?.[layer as BiminiLayer];
        return typeof storedVisible === "boolean" ? storedVisible : visible;
      }),
    }),
  });

  return {
    overlay: computed({
      get: () => state.value.overlay,
      set: (overlay) => (state.value = { ...state.value, overlay }),
    }),
    isLayerVisible: (layer) => state.value.layers[layer],
    setLayer: (layer, visible) =>
      (state.value = { ...state.value, layers: { ...state.value.layers, [layer]: visible } }),
  };
}

export const provideBiminiViewContext = (context: BiminiViewContext) =>
  provide(CONTEXT_KEY, context);

export const useBiminiViewContext = (): BiminiViewContext => {
  const context = inject<BiminiViewContext>(CONTEXT_KEY);
  if (!context) {
    throw new Error("BiminiViewContext not provided");
  }
  return context;
};

const LEVELS = [
  HeatingState.HeatingLow,
  HeatingState.HeatingMedium,
  HeatingState.HeatingHigh,
] as const;

/** The third of a 0..1 scale a share falls in, clamped to it. */
export const levelOf = (share: number) =>
  LEVELS[Math.min(Math.max(Math.floor(share * LEVELS.length), 0), LEVELS.length - 1)];

/**
 * The level of each string on the heat scale of an overlay. Heat is scaled to the peak heat of the
 * string, so a dark night leaves every panel low; flow and temperature have no such peak and are
 * scaled between the lowest and highest string. Strings without a reading get no level.
 */
export function overlayLevels(
  overlay: BiminiOverlay,
  readings: StringReading[],
): Partial<Record<PvtStringField, HeatingLevel>> {
  if (overlay === BiminiOverlay.None) {
    return {};
  }
  if (overlay === BiminiOverlay.Heat) {
    return Object.fromEntries(
      readings
        .filter(({ heat }) => heat !== undefined)
        .map(({ field, heat, peakHeat }) => [field, levelOf((heat ?? 0) / peakHeat)]),
    );
  }

  const valueOf = (reading: StringReading) =>
    overlay === BiminiOverlay.Flow ? reading.flow : reading.temperature;
  const measured = readings.flatMap((reading) => {
    const value = valueOf(reading);
    return value === undefined ? [] : [{ field: reading.field, value }];
  });
  const low = minBy(measured, "value")?.value ?? 0;
  const high = maxBy(measured, "value")?.value ?? 0;

  return Object.fromEntries(
    measured.map(({ field, value }) => [
      field,
      // Strings that all read the same sit in the middle of the scale.
      high === low ? HeatingState.HeatingMedium : levelOf((value - low) / (high - low)),
    ]),
  );
}
