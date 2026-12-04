import { createContext } from "reka-ui";
import type { Ref } from "vue";
import { SOLAR_PANEL_OPACITY } from "./solar.consts";
import type { SolarBiminiPlace } from "./solar.types";

/**
 * How strongly a bimini's panels show at an array's `power`: the more of its `peakPower` it gives,
 * the stronger. Faintest while the power is unknown.
 */
export function getSolarPanelOpacity(power: unknown, peakPower: number): number {
  const share =
    typeof power === "number" && peakPower > 0 ? Math.min(Math.max(power / peakPower, 0), 1) : 0;
  return SOLAR_PANEL_OPACITY.min + share * (SOLAR_PANEL_OPACITY.max - SOLAR_PANEL_OPACITY.min);
}

/** A line's points as SVG `points`. */
export const toSvgPoints = (points: readonly (readonly number[])[]) =>
  points.map(([x, y]) => `${x},${y}`).join(" ");

type SolarBiminiContext = {
  path: Ref<SolarBiminiPlace["path"]>;
  width: Ref<SolarBiminiPlace["width"]>;
  panelsId: string;
};

/** A bimini tells its arrays its outline and its panels' pattern, so each shades its own part. */
export const [injectSolarBiminiContext, provideSolarBiminiContext] =
  createContext<SolarBiminiContext>("SolarBimini");
