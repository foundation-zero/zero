import {
  SOLAR_PANEL_DIMENSIONS,
  SOLAR_PANEL_PEAK_HEAT,
  SolarPanelSize,
} from "./solar-panel.consts";

/** Peak heat of a panel in W; a small panel by its share of a large panel's area. */
export function solarPanelPeakHeat(size = SolarPanelSize.Large) {
  return (
    (SOLAR_PANEL_PEAK_HEAT * SOLAR_PANEL_DIMENSIONS[size].width) /
    SOLAR_PANEL_DIMENSIONS[SolarPanelSize.Large].width
  );
}
