import type { HeatLevel } from "../bimini-view";
import { SolarPanelOrientation, SolarPanelSize } from "./solar-panel.consts";

export type SolarPanelProps = {
  size?: SolarPanelSize;
  orientation?: SolarPanelOrientation;
  /** Level of the panel on the heat scale of the overlay; undefined shows no overlay. */
  level?: HeatLevel;
  /** Whether to draw the cells of the panel. */
  grid?: boolean;
  /** Whether to draw the heat pipe behind the panel, coloured by `level`. */
  pipes?: boolean;
  /** Rendered size, when a layout draws its panels larger than `SOLAR_PANEL_DIMENSIONS`. */
  width?: number;
  height?: number;
};
