import { createContext } from "reka-ui";
import type { Ref } from "vue";
import { SOLAR_PANEL_OPACITY } from "./solar.consts";
import type { SolarBiminiPlace } from "./solar.types";

/**
 * How strongly a bimini's panels show at an array's `power`: the more of its `peakPower` it gives,
 * the stronger. Faintest while the power is unknown or not a number.
 */
export function getSolarPanelOpacity(power: unknown, peakPower: number): number {
  const share =
    typeof power === "number" && Number.isFinite(power) && peakPower > 0
      ? Math.min(Math.max(power / peakPower, 0), 1)
      : 0;
  return SOLAR_PANEL_OPACITY.min + share * (SOLAR_PANEL_OPACITY.max - SOLAR_PANEL_OPACITY.min);
}

type SolarBiminiContext = {
  path: Ref<SolarBiminiPlace["path"]>;
  width: Ref<SolarBiminiPlace["width"]>;
  panelsId: string;
};

/** A bimini tells its arrays its outline and its panels' pattern, so each shades its own part. */
export const [injectSolarBiminiContext, provideSolarBiminiContext] =
  createContext<SolarBiminiContext>("SolarBimini");
