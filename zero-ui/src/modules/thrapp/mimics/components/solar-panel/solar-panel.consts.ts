export const FIGMA_URL =
  "https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=9138-285162";

export const enum SolarPanelSize {
  Large = "large",
  Small = "small",
}

export const enum SolarPanelOrientation {
  Portrait = "portrait",
  Landscape = "landscape",
}

/** Portrait dimensions; landscape panels swap width and height. */
export const SOLAR_PANEL_DIMENSIONS: Record<SolarPanelSize, { width: number; height: number }> = {
  [SolarPanelSize.Large]: { width: 27, height: 36 },
  [SolarPanelSize.Small]: { width: 14, height: 36 },
};

/** Cell grid of the portrait panel, as x positions of the columns and y positions of the rows. */
export const SOLAR_PANEL_GRID: Record<SolarPanelSize, { columns: number[]; rows: number[] }> = {
  [SolarPanelSize.Large]: {
    columns: [2.77, 5.77, 8.77, 11.77, 14.77, 17.77, 20.77, 23.77],
    rows: [2.9, 5.9, 8.9, 11.9, 14.9, 17.9, 20.9, 23.9, 26.9, 29.82, 32.75],
  },
  [SolarPanelSize.Small]: {
    columns: [2.33, 5.44, 8.56, 11.67],
    rows: [2.9, 5.9, 8.9, 11.9, 14.9, 17.9, 20.9, 23.9, 26.9, 29.82, 32.75],
  },
};

/**
 * The heat pipe that meanders behind a portrait panel, from Figma: its path, the box it fills in the
 * panel, the view box of the drawing once turned and the turn that stands it up in that box.
 */
export const SOLAR_PANEL_HEAT_PIPE: Record<
  SolarPanelSize,
  {
    d: string;
    viewBox: { width: number; height: number };
    box: { x: number; y: number; width: number; height: number };
    transform: string;
  }
> = {
  [SolarPanelSize.Large]: {
    d: "M0.000107539 19.4392L30.489 19.4391M4.5075 13.0895L9.52868 13.0895M4.5075 13.0895L30.2566 13.0895M4.5075 6.73232L30.2566 6.73232M4.50726 0.375006L34.996 0.375006M30.4806 16.2642L4.53853 16.2642M30.4806 9.90704L4.53853 9.90704M30.4806 3.54974L4.53853 3.54974M4.545 16.2694C3.5349 16.2694 2.71605 15.5575 2.71605 14.6794C2.71605 13.8013 3.5349 13.0895 4.545 13.0895M4.545 9.9121C3.5349 9.9121 2.71605 9.20027 2.71605 8.32217C2.71605 7.44408 3.5349 6.73225 4.545 6.73225M4.545 3.55485C3.5349 3.55485 2.71605 2.84302 2.71605 1.96493C2.71605 1.08683 3.5349 0.375 4.545 0.375M30.2423 19.444C31.2524 19.444 32.0712 18.7322 32.0712 17.8541C32.0712 16.976 31.2524 16.2642 30.2423 16.2642M30.2423 13.0867C31.2524 13.0867 32.0712 12.3749 32.0712 11.4968C32.0712 10.6187 31.2524 9.90686 30.2423 9.90686M30.2423 6.72958C31.2524 6.72958 32.0712 6.01775 32.0712 5.13966C32.0712 4.26156 31.2524 3.54973 30.2423 3.54973",
    viewBox: { width: 19.819, height: 34.9961 },
    box: { x: 3.97, y: 0.5, width: 19.07, height: 35 },
    // Drawn lying down, turned a quarter clockwise to run along the panel.
    transform: "translate(19.819 0) rotate(90)",
  },
  [SolarPanelSize.Small]: {
    d: "M3.68133 31.8564L13.0019 31.8564M3.65142 27.9194L9.27728 27.9194M3.65142 20.0579L9.27728 20.0579M3.65142 12.1868L9.27728 12.1868M3.65142 4.31567L9.27728 4.31567M9.32623 23.9885L3.70037 23.9885M9.32623 16.1174L3.70037 16.1174M9.32623 8.24634L3.70037 8.24634M9.32623 0.378661L0.000146832 0.375M3.69366 31.8564C2.56192 31.8564 1.64447 30.9751 1.64447 29.8879C1.64447 28.8007 2.56192 27.9194 3.69366 27.9194M3.69366 23.9949C2.56192 23.9949 1.64447 23.1135 1.64447 22.0263C1.64447 20.9391 2.56192 20.0578 3.69366 20.0578M3.69366 16.1238C2.56192 16.1238 1.64447 15.2424 1.64447 14.1552C1.64447 13.0681 2.56192 12.1867 3.69366 12.1867M3.69366 8.25269C2.56192 8.25269 1.64446 7.37134 1.64446 6.28415C1.64446 5.19696 2.56192 4.31562 3.69366 4.31562M9.28399 27.9255C10.4157 27.9255 11.3332 27.0442 11.3332 25.957C11.3332 24.8698 10.4157 23.9885 9.28399 23.9885M9.28399 20.0544C10.4157 20.0544 11.3332 19.1731 11.3332 18.0859C11.3332 16.9987 10.4157 16.1174 9.28399 16.1174M9.28399 12.1833C10.4157 12.1833 11.3332 11.302 11.3332 10.2148C11.3332 9.12762 10.4157 8.24628 9.28399 8.24628M9.28399 4.31225C10.4157 4.31225 11.3332 3.43091 11.3332 2.34372C11.3332 1.25653 10.4157 0.375185 9.28399 0.375185",
    viewBox: { width: 13.0019, height: 32.2314 },
    box: { x: 0.5, y: 1.88, width: 13, height: 32.23 },
    transform: "rotate(180 6.50095 16.1157)",
  },
};

/**
 * Peak heat of a large panel in W: the design heat of the energy recovery diagram 9450001-7,
 * 16 kW over 45 panels and 8 kW over 22.
 */
export const SOLAR_PANEL_PEAK_HEAT = 360;
