import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType, ThrusterMode } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { withDemo, type DemoValue } from "../../../lib/demo.utils";
import { THRUSTERS } from "../../thrusters";
import type {
  ShipThrusterPlace,
  ThrusterDialTone,
  ThrusterInverterPlace,
  ThrusterModeSource,
} from "./thruster.types";

const [fwd, aft] = THRUSTERS;

/**
 * The two azimuth thrusters on the widget: the bow pod (SPS286, up to 250 kW) and the stern pod
 * (SPS386, up to 400 kW), as in the propulsion control description 9415010. Each dial's top left
 * corner is at `dial`; its power chip is centred on `chip.x` with its top at `chip.y`.
 */
export const SHIP_THRUSTERS: readonly ShipThrusterPlace[] = [
  {
    thruster: fwd.thruster,
    maxPower: 250e3, // W
    dial: { x: 269.4, y: 245.23 },
    chip: { x: 294.9, y: 308.09 },
    sources: fwd.sources,
  },
  {
    thruster: aft.thruster,
    maxPower: 400e3, // W
    dial: { x: 269.4, y: 560.4 },
    chip: { x: 294.9, y: 538.63 },
    sources: aft.sources,
  },
];

/** In the demo an inverter runs while its thruster isn't off. */
const demoRunsWith =
  (mode: ThrusterModeSource): DemoValue =>
  (demoValueOf) =>
    computed(() => {
      const value = demoValueOf(mode)?.value;
      return value === undefined ? undefined : value !== ThrusterMode.Off;
    });

/**
 * Whether an inverter runs. Not served yet (ZERO-2782): each has its own placeholder source, with a
 * demo value that follows its thruster.
 */
const activeSource = (mode: ThrusterModeSource) =>
  withDemo(getField(SensorComponentType.Pcs, "thrusters", "placeholder"), demoRunsWith(mode));

/**
 * Each thruster's two DC/AC inverters on the ring, `=13.31-U101/U102` for the bow thruster and
 * `=13.11-U101/U102` for the stern thruster, their top left corners at `x`, `y`. Those to starboard
 * are mirrored.
 */
export const THRUSTER_INVERTERS: readonly ThrusterInverterPlace[] = [
  {
    inverter: "=13.31-U101",
    x: 152,
    y: 240.2,
    side: "port",
    active: activeSource(fwd.sources.mode),
  },
  {
    inverter: "=13.31-U102",
    x: 401,
    y: 239.2,
    side: "starboard",
    active: activeSource(fwd.sources.mode),
  },
  {
    inverter: "=13.11-U101",
    x: 152,
    y: 560.67,
    side: "port",
    active: activeSource(aft.sources.mode),
  },
  {
    inverter: "=13.11-U102",
    x: 401,
    y: 557.68,
    side: "starboard",
    active: activeSource(aft.sources.mode),
  },
];

/** An inverter's DC/AC symbol as designed, drawn in a 34 × 34 box shown at `width` × `height`. */
export const THRUSTER_INVERTER = {
  width: 35,
  height: 34.83,
  viewBox: 34,
  box: { x: 0.5, y: 0.5, size: 33 },
  diagonal: "M1.01 33.01L33.01 1.01",
  dc: ["M17.48 5.34H4.85", "M8.98 9.05H4.85", "M17.41 9.05H13.07"],
  ac: "M15.59 26.24C15.59 26.24 18.68 23.61 21.31 26.24C23.93 28.86 27.02 26.24 27.02 26.24",
} as const;

/**
 * A thruster's dial as designed, drawn in a 59.38 square shown at `size`: a rim, a dark disc that
 * fills from the bottom with the thruster's power, port (left) and starboard (right) edges, and a
 * needle with the pod at its end, turned to the azimuth. At 0° the pod points aft.
 */
const DIAL_BOX = 59.38;
const DIAL_CENTRE = DIAL_BOX / 2;
const EDGE_RADIUS = 18.25;

/** Half a circle round the dial's centre, from the top down its left (port) or right (starboard). */
const edge = (side: "port" | "starboard") =>
  `M${DIAL_CENTRE} ${DIAL_CENTRE - EDGE_RADIUS}A${EDGE_RADIUS} ${EDGE_RADIUS} 0 0 ${side === "port" ? 0 : 1} ${DIAL_CENTRE} ${DIAL_CENTRE + EDGE_RADIUS}`;

export const THRUSTER_DIAL = {
  size: 57.76,
  viewBox: `0 0 ${DIAL_BOX} ${DIAL_BOX}`,
  box: DIAL_BOX,
  centre: DIAL_CENTRE,
  rim: { radius: 28.69, width: 2 },
  disc: {
    offset: 10.74,
    radius: 18.95,
    /** The fill stays inside the port and starboard edges. */
    inner: 17.54,
    /** The disc's own part of the dial, to draw on it in the dial's units. */
    viewBox: "10.74 10.74 37.9 37.9",
  },
  ticks: { radius: 19.27, width: 0.63, dash: "0.25 1" },
  edges: { port: edge("port"), starboard: edge("starboard"), width: 1.41 },
  needle: {
    from: 29.79,
    to: 56.15,
    /** A bar from the centre that narrows to a point past the pod. */
    path: `M${DIAL_CENTRE - 0.75} 29.79H${DIAL_CENTRE + 0.75}V53.15L${DIAL_CENTRE} 56.15L${DIAL_CENTRE - 0.75} 53.15Z`,
  },
  pod: {
    transform: "translate(42.3 53.69) rotate(180)",
    path: "M9.76 6.12L9.63 6.57C11.57 7.08 13.61 7.08 15.55 6.57L15.5 6.12C15.5 6.07 15.51 6.02 15.52 5.97L15.64 5.63C15.69 5.47 15.84 5.38 16 5.39C16.75 5.35 18.5 5.27 19.51 5.27C20.78 5.27 22.19 5.3 23.31 5.2C23.82 5.16 24.45 5.03 24.99 4.89C25.34 4.81 25.37 4.35 25.04 4.22C23.02 3.38 19.86 2.22 18.37 2.22C16.67 2.22 15.74 2.91 15.45 2.91C15.23 2.91 15.17 2.9 15.17 2.89L15.15 2.85C14.82 2.09 14.33 1.39 13.73 0.8L13.1 0.19C12.84 -0.06 12.43 -0.06 12.17 0.19L11.54 0.8C10.93 1.39 10.45 2.09 10.11 2.86L10.1 2.88C10.1 2.89 10.04 2.9 9.81 2.9C9.53 2.9 8.6 2.2 6.9 2.2C5.41 2.2 2.25 3.37 0.23 4.21C-0.1 4.34 -0.07 4.8 0.28 4.88C0.82 5.01 1.45 5.14 1.96 5.19C3.08 5.28 4.49 5.26 5.76 5.26C6.77 5.26 8.52 5.34 9.27 5.38C9.42 5.37 9.57 5.47 9.62 5.62L9.74 5.97C9.76 6.02 9.77 6.07 9.76 6.12Z",
  },
} as const;

/**
 * A thruster's dial by its mode: purple with a sheen sliding down while it uses power, lime with a
 * green fill and a sheen sliding up while it regenerates, and its pod in the brand colour while it is off or its mode is unknown.
 */
export const THRUSTER_DIAL_TONES: Record<ThrusterMode, ThrusterDialTone> = {
  [ThrusterMode.Off]: { pod: "fill-brand", scale: "consumption", flow: "idle" },
  [ThrusterMode.Propulsion]: {
    pod: "fill-energy-consumption-high",
    scale: "consumption",
    flow: "discharging",
  },
  [ThrusterMode.Maneuvering]: {
    pod: "fill-energy-consumption-high",
    scale: "consumption",
    flow: "discharging",
  },
  [ThrusterMode.Regeneration]: { pod: "fill-attention", scale: "generation", flow: "charging" },
};

/**
 * How long a propeller takes for half a turn, in seconds, from the least power to the most: five
 * steps, so it speeds up with the power without changing speed at every reading.
 */
export const PROPELLER_HALF_TURNS = [1.2, 0.85, 0.6, 0.42, 0.3] as const;
