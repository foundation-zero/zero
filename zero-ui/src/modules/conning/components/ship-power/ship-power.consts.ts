import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { demoState, withDemo } from "../../lib/demo.utils";
import type { RingCouplingPlace } from "./ship-power.types";

/**
 * The Ship Power widget as designed: 591 × 996, the boat seen from above in the middle, the power
 * ring around it and the battery banks on the sides. Its parts are placed in these units.
 */
export const SHIP_POWER = { width: 591, height: 996 } as const;

/**
 * The 700 VDC ring round the boat, as drawn in the design ("Ring of boat"), with its top left corner
 * at `x`, `y`: the ring itself, broken where the couplings sit, the two lines crossing over the
 * boat, and the buses across it fore and aft. The stubs down to the solar sources come with those.
 */
export const POWER_RING = {
  x: 81.11,
  y: 18.44,
  lines: [
    { width: 2, path: "M1.52197 559.37H427.825" },
    { width: 2, path: "M1.52197 237.825H427.825" },
    {
      width: 2,
      path: "M427.627 313.542V315.664C427.627 322.96 422.691 329.333 415.626 331.156L14.3201 434.739C7.25518 436.563 2.31885 442.935 2.31885 450.231V514.539",
    },
    {
      width: 2,
      path: "M2.31885 322.375V322.819C2.31885 330.088 7.2195 336.444 14.25 338.293L416.101 443.958C423.132 445.807 428.032 452.163 428.032 459.432V515.868",
    },
    {
      width: 3,
      path: "M246.295 1.81104H412.02C420.857 1.81104 428.02 8.97448 428.02 17.811V246.558",
    },
    {
      width: 3,
      path: "M246.295 863.125H412.02C420.857 863.125 428.02 855.961 428.02 847.125V696.869",
    },
    { width: 3, path: "M183.934 1.5H18.2095C9.37291 1.5 2.20947 8.66344 2.20947 17.5V249.073" },
    {
      width: 3,
      path: "M183.934 863.747H18.2095C9.37291 863.747 2.20947 856.583 2.20947 847.747V696.868",
    },
    { width: 3, path: "M1.50635 636.084L1.97457 528.459" },
    { width: 3, path: "M429.229 636.082L428.236 529.347" },
  ],
} as const;

/**
 * Whether a coupling is closed (true) or open (false). Not served yet (ZERO-2782): each coupling has
 * its own placeholder source. Like the Conning's other placeholders it borrows a THRS sensor field
 * type, which nothing reads; only its demo value is shown.
 */
const couplingSource = (states: boolean[]) =>
  withDemo(
    getField(SensorComponentType.Temperature, "thrusters", "placeholder"),
    demoState(states),
  );

/** The demo keeps most couplings closed, and opens and closes the two amidships. */
const alwaysClosed = () => couplingSource([true]);
const sometimesOpen = () => couplingSource([true, false]);

/**
 * The ring's eight couplings (MDC CPL 01–08 on the single line), named by where they sit, with the
 * top left corner of each at `x`, `y` and its state's `source`. Those in the sides stand upright;
 * the two across the bow and the stern lie on their side.
 */
export const RING_COUPLINGS = [
  { coupling: "bow", x: 258, y: 0, orientation: "horizontal", source: alwaysClosed() },
  { coupling: "portFwd", x: 62, y: 260.1, orientation: "vertical", source: alwaysClosed() },
  { coupling: "portMid", x: 62, y: 477.72, orientation: "vertical", source: sometimesOpen() },
  { coupling: "portAft", x: 62, y: 645.26, orientation: "vertical", source: alwaysClosed() },
  { coupling: "stern", x: 258, y: 860.89, orientation: "horizontal", source: alwaysClosed() },
  { coupling: "starboardAft", x: 488, y: 645.26, orientation: "vertical", source: alwaysClosed() },
  { coupling: "starboardMid", x: 488, y: 478.37, orientation: "vertical", source: sometimesOpen() },
  { coupling: "starboardFwd", x: 488, y: 258.11, orientation: "vertical", source: alwaysClosed() },
] as const satisfies readonly RingCouplingPlace[];

/** A coupling drawn upright: 40.78 × 79.65, its contacts on the vertical centre line. */
export const RING_COUPLING = {
  width: 40.78,
  height: 79.65,
  centre: 20.96,
  contacts: { top: 18.69, bottom: 59.41, radius: 3.47 },
  /** Where the blade swings to when the coupling is open. */
  openBlade: 33.6,
  box: { y: 9.55, height: 59 },
} as const;

/** The ring's bus segments' names, as in the design, at the top left of each. */
export const RING_SEGMENT_LABELS = [
  { label: "PO5", x: 97.43, y: 39.81 },
  { label: "PO6", x: 463.38, y: 39.81 },
  { label: "PO1", x: 92.85, y: 594.99 },
  { label: "PO4", x: 474.52, y: 595.1 },
  { label: "PO2", x: 99.55, y: 864.63 },
  { label: "PO3", x: 463.04, y: 865.87 },
] as const;
