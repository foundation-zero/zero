export const FIGMA_URL =
  "https://www.figma.com/design/DDNAUHsV56fQMTh3Ej76gL/App-screens---On-board-monitoring?node-id=11642-26887";

/** What the panels of the bimini are shaded by. */
export const BiminiOverlay = {
  None: "None",
  Heat: "Heat",
  Flow: "Flow",
  Temperature: "Temperature",
} as const;
export type BiminiOverlay = (typeof BiminiOverlay)[keyof typeof BiminiOverlay];

/** The overlays, in the order of the segmented control. */
export const BIMINI_OVERLAYS = [
  BiminiOverlay.None,
  BiminiOverlay.Heat,
  BiminiOverlay.Flow,
  BiminiOverlay.Temperature,
] as const;

/** Layers of the bimini the viewer can show or hide. */
export const BiminiLayer = {
  Names: "Names",
  Values: "Values",
  Groups: "Groups",
  SolarGrid: "SolarGrid",
  HeatPipes: "HeatPipes",
} as const;
export type BiminiLayer = (typeof BiminiLayer)[keyof typeof BiminiLayer];

/** The layers, in the order they are shown. */
export const BIMINI_LAYERS = [
  BiminiLayer.Names,
  BiminiLayer.Values,
  BiminiLayer.Groups,
  BiminiLayer.SolarGrid,
  BiminiLayer.HeatPipes,
] as const;

/** Level of a panel on the heat scale of the overlay and its heat pipes. */
export const HeatLevel = {
  Low: "low",
  Medium: "medium",
  High: "high",
} as const;
export type HeatLevel = (typeof HeatLevel)[keyof typeof HeatLevel];

/** Key in localStorage of the bimini view. */
export const BIMINI_VIEW_STORAGE_KEY = "biminiView";

/** Classes per string colour, written out in full for Tailwind to find. */
export const STRING_COLOUR_CLASSES = {
  1: { dot: "bg-string-1", outline: "stroke-string-1" },
  2: { dot: "bg-string-2", outline: "stroke-string-2" },
  3: { dot: "bg-string-3", outline: "stroke-string-3" },
  4: { dot: "bg-string-4", outline: "stroke-string-4" },
  5: { dot: "bg-string-5", outline: "stroke-string-5" },
  6: { dot: "bg-string-6", outline: "stroke-string-6" },
} as const;
