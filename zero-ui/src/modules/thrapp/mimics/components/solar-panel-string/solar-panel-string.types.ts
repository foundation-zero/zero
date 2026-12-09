import { SolarPanelOrientation, SolarPanelSize } from "../solar-panel";

export type SolarPanelPlacement = {
  x: number;
  y: number;
  size?: SolarPanelSize;
  orientation?: SolarPanelOrientation;
  /** Rendered size, when the layout draws its panels larger than their own size. */
  width?: number;
  height?: number;
};

/** A rectangular frame, or an arbitrary outline path for strings that are not rectangular. */
export type SolarPanelStringFrame =
  | { x: number; y: number; width: number; height: number }
  | { d: string };

export type SolarPanelStringLabel = {
  /** Centre of the label. */
  x: number;
  y: number;
  vertical?: boolean;
  /** Grows a taller label up from the bottom of a one-row label at `y`, clear of the panels below. */
  growUp?: boolean;
};

export type SolarPanelStringProps = {
  frame: SolarPanelStringFrame;
  panels: SolarPanelPlacement[];
  label?: SolarPanelStringLabel;
};
