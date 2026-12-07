import type { Station } from "../../sailing/sailing.consts";

/**
 * The two helm stations on the main bimini, as in the design ("Frame 147"): a dark bar across the
 * bimini's aft half, its top left corner at `x`, `y`, with the port station's helm left and the
 * starboard station's right. Each helm is drawn upright, with its hub to port and its spoke to
 * starboard, and turned a quarter anticlockwise round its top left corner at `x`, `y`, so it lies
 * across the boat with its spoke forward.
 */
export const HELM_STATIONS = {
  x: 251.9,
  y: 631.54,
  width: 92.79,
  height: 11.61,
  radius: 3.89,
  helms: [
    { station: "port", x: 259.68, y: 639.26 },
    { station: "starboard", x: 305.1, y: 639.26 },
  ] as const satisfies readonly { station: Station; x: number; y: number }[],
  helm: {
    width: 0.97,
    rim: "M1.73 0V31.8",
    hub: "M1.69 17.87A1.69 1.69 0 0 1 1.69 14.5Z",
    spoke: "M1.66 16.29H3.83",
  },
} as const;
