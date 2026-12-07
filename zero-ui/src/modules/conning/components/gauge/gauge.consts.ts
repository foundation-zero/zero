import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoNumber, withDemo } from "../../lib/demo.utils";
import { atpxValue, withLive } from "../../lib/live.utils";
import type { GaugeFade } from "./gauge.types";

/**
 * The rudder angle and the heel, live from the A+T processor. Both are in degrees: a negative
 * rudder angle is to port; a negative heel is starboard side down, as in the design.
 */
const gaugePlaceholder = () =>
  getField(SensorComponentType.Temperature, "thrusters", "placeholder");

export const GAUGE_SOURCES = {
  rudderAngle: withLive(
    withDemo(gaugePlaceholder(), demoNumber(-35, 35)),
    atpxValue("rudderAngleDeg"),
  ),
  heel: withLive(withDemo(gaugePlaceholder(), demoNumber(-25, 25)), atpxValue("heelAngleDeg")),
};

/** Both gauges have their zero straight down: compass angle 180°. */
export const GAUGE_BOTTOM = 180;

/**
 * The rudder dial, 143 wide. The needle turns `scale` times the rudder angle, so the scale's ±45°
 * reaches 135° round each side. Each tick has thin dark edges, `edge` wide, to stand out on the
 * coloured bands.
 */
export const RUDDER = {
  radius: 71.5,
  scale: 3,
  max: 45,
  band: { inner: 64.8, outer: 71.8 },
  /** The design's fades: strongest at the bottom, gone near the ends, drawn at 80%. */
  fades: {
    port: { x1: 0.54, y1: 93.13, x2: -62.36, y2: -59.76 },
    starboard: { x1: 3.44, y1: 75.71, x2: 64.4, y2: -61.69 },
  } satisfies Record<string, GaugeFade>,
  ticks: {
    step: 5,
    majorStep: 10,
    inner: 59.2,
    minorInner: 65.4,
    outer: 72.2,
    width: 2.75,
    edge: 0.45,
  },
  labels: { values: [10, 20, 30], radius: 48 },
  needle: {
    width: 6,
    path: "M5.99953 0C3.99968 0.0251699 1.99984 0.0503399 0 0.0755098C0.0419044 0.92184 0.0838089 1.76817 0.125713 2.6145C0.879992 17.8484 1.63427 33.0824 2.38855 48.3163C2.43045 49.1626 2.47236 50.009 2.51426 50.8553C2.52864 51.1427 2.66005 51.4168 2.87339 51.6175C3.08709 51.8182 3.36523 51.9289 3.65282 51.9253C3.9404 51.9217 4.21566 51.804 4.42425 51.598C4.63247 51.392 4.75694 51.1147 4.76408 50.827C4.78467 49.9799 4.80526 49.1328 4.82586 48.2856C5.19649 33.0375 5.56712 17.7894 5.93775 2.54135C5.95834 1.69423 5.97893 0.847116 5.99953 0Z",
  },
} as const;

/**
 * The heel scale: two arcs below the centre, a degree of heel per degree of arc, from -45° on the
 * left to 45° on the right. Seen from behind, a boat heeling to starboard swings its keel to the
 * left, so that heel is negative. The drawing is 157 × 142 and clips the circle the arcs lie on.
 */
export const HEEL = {
  width: 157,
  height: 142,
  /** Where the centre of the arcs sits, from the top of the drawing. */
  centre: 46.8,
  max: 45,
  band: { inner: 70.5, outer: 78.3 },
  /** The design's fades, which run at an angle: about 73% at 0°, almost gone at ±45°. */
  fades: {
    port: { x1: 13.41, y1: 91.69, x2: -53.19, y2: 53.24 },
    starboard: { x1: -15.85, y1: 91.42, x2: 55.94, y2: 49.98 },
  } satisfies Record<string, GaugeFade>,
  labels: { values: [-45, 0, 45], radius: 87 },
  needle: {
    width: 12.1941,
    /** The keel starts this far below the centre, under the boat. */
    offset: 5,
    path: "M11.086 0C7.75995 3.85153e-05 4.43393 7.70306e-05 1.10791 0.000115546C0.862739 0.965494 0.658259 1.93087 0.49447 2.89625C0.164801 4.83933 -2.28882e-05 6.7824 0 8.72547C0.000150204 21.7014 3.13191 34.6773 4.60004 47.6533C4.87811 50.111 5.10074 52.5687 5.32764 55.0265C5.41676 55.9918 5.50655 56.9572 5.60061 57.9226C5.93194 57.9226 6.26328 57.9226 6.59461 57.9226C6.68865 56.9572 6.77841 55.9918 6.86751 55.0265C7.09436 52.5687 7.31693 50.111 7.59495 47.6532C9.06277 34.6773 12.1942 21.7013 12.1941 8.72533C12.1941 6.78226 12.0292 4.83919 11.6995 2.89612C11.5357 1.93075 11.3312 0.965373 11.086 0Z",
  },
} as const;

/**
 * The boat seen from behind, as drawn in the design: 106.8 × 35.9, with the wordmark on its deck.
 * Its centre sits `offset` above the centre of the heel arcs, about which it heels.
 */
export const HEEL_BOAT = {
  width: 106.798,
  height: 35.946,
  offset: -8,
  hull: "M6.51696 22.139C0.331544 17.9172 0.0942396 8.35273 0.748765 4.09821C11.4792 2.67858 25.8193 0.5 53.3975 0.5C80.9756 0.5 95.3183 2.67853 106.049 4.09815C106.703 8.35268 106.466 17.9172 100.281 22.139C92.5488 27.4162 69.3535 31.5889 63.8308 32.8162C58.3081 34.0434 54.5706 34.4145 53.4187 35.3121C52.2668 34.4145 48.4894 34.0435 42.9667 32.8162C37.444 31.5889 14.2487 27.4162 6.51696 22.139Z",
  deck: "M99.217 8.95762C99.4302 16.9163 94.939 18.751 90.4766 20.6825C83.3351 23.7735 62.8558 27.3769 59.5727 28.1064C56.2896 28.836 54.4244 29.3154 53.3984 29.5903C52.3725 29.3154 50.5078 28.8361 47.2247 28.1065C43.9416 27.3769 23.4623 23.7736 16.3208 20.6825C11.8585 18.7511 7.3673 16.9163 7.58047 8.95764C13.9595 8.1137 36.9951 6.22185 53.3897 6.22185C69.7843 6.22185 92.838 8.11368 99.217 8.95762Z",
  /** The teak deck's colours, which have no token. */
  teak: ["#766A5C", "#998B79"],
  /** Where the wordmark sits on the deck, and how wide. */
  wordmark: { x: 31.9, y: 12.1, width: 42.5 },
} as const;
