import { getField } from "@/modules/thrapp/mimics/providers";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import type { RingSwitch } from "../../../graphql/queries";
import { demoState, withDemo } from "../../../lib/demo.utils";
import { withLive } from "../../../lib/live.utils";
import { couplingClosed } from "../../../lib/marpower.utils";
import type { RingCouplingPlace } from "./power-ring.types";

/**
 * The 700 VDC ring round the boat, as drawn in the design ("Ring of boat"), with its top left corner
 * at `x`, `y`: the ring itself, broken where the couplings sit, the two lines crossing over the
 * boat, and the buses across it fore and aft. The stubs down to the solar arrays come with those.
 * Its sides run along the `rails`, which the couplings sit on, and break off at the edges of each
 * coupling's box, where its leads take over; in the design they drift by up to a unit from one
 * segment to the next, and run on into some couplings.
 */
export const POWER_RING = {
  x: 81.11,
  y: 18.44,
  rails: { port: 2.21, starboard: 428.02, top: 2.52, bottom: 863.41 },
  lines: [
    { width: 2, path: "M2.21 559.37H428.02" },
    { width: 2, path: "M2.21 237.825H428.02" },
    {
      width: 2,
      path: "M428.02 308.22V315.664C428.02 322.96 423.084 329.333 416.019 331.156L14.211 434.739C7.146 436.563 2.21 442.935 2.21 450.231V468.83",
    },
    {
      width: 2,
      path: "M2.21 310.21V322.819C2.21 330.088 7.111 336.444 14.141 338.293L416.089 443.958C423.12 445.807 428.02 452.163 428.02 459.432V469.48",
    },
    {
      width: 3,
      path: "M246.99 2.52H412.02C420.857 2.52 428.02 9.684 428.02 18.52V249.22",
    },
    {
      width: 3,
      path: "M246.99 863.41H412.02C420.857 863.41 428.02 856.246 428.02 847.41V695.37",
    },
    { width: 3, path: "M187.99 2.52H18.21C9.373 2.52 2.21 9.684 2.21 18.52V251.21" },
    {
      width: 3,
      path: "M187.99 863.41H18.21C9.373 863.41 2.21 856.246 2.21 847.41V695.37",
    },
    { width: 3, path: "M2.21 636.37V527.83" },
    { width: 3, path: "M428.02 636.37V528.48" },
  ],
} as const;

/**
 * A coupling drawn upright: 40.78 × 79.65, its contacts on the vertical centre line, its leads from
 * the edges of its box to its contacts.
 */
export const RING_COUPLING = {
  width: 40.78,
  height: 79.65,
  centre: 20.96,
  contacts: { top: 18.69, bottom: 59.41, radius: 3.47 },
  /** Where the blade swings to when the coupling is open. */
  openBlade: 33.6,
  box: { y: 9.55, height: 59 },
} as const;

/**
 * Whether a coupling is closed (true) or open (false), live from its switch in MarPower. Each
 * coupling has its own placeholder source. Like the Conning's other placeholders it borrows a THRS
 * sensor field type, which nothing reads.
 */
const couplingSource = (coupling: RingSwitch, states: boolean[]) =>
  withLive(
    withDemo(
      getField(SensorComponentType.Temperature, "thrusters", "placeholder"),
      demoState(states),
    ),
    couplingClosed(coupling),
  );

/** The demo keeps most couplings closed, and opens and closes the two amidships. */
const alwaysClosed = (coupling: RingSwitch) => couplingSource(coupling, [true]);
const sometimesOpen = (coupling: RingSwitch) => couplingSource(coupling, [true, false]);

/** Where a coupling's top left corner goes for its centre line to lie on a rail of the ring. */
const { rails } = POWER_RING;
const port = POWER_RING.x + rails.port - RING_COUPLING.centre;
const starboard = POWER_RING.x + rails.starboard - RING_COUPLING.centre;
const bow = POWER_RING.y + rails.top - RING_COUPLING.centre;
const stern = POWER_RING.y + rails.bottom - RING_COUPLING.centre;

/**
 * The ring's eight couplings (MDC CPL 01–08 on the single line, `=05.71`–`=05.78`), named by where
 * they sit, with the top left corner of each at `x`, `y` and its state's `source`. Those in the sides stand upright;
 * the two across the bow and the stern lie on their side.
 */
export const RING_COUPLINGS = [
  { coupling: "bow", x: 258, y: bow, orientation: "horizontal", source: alwaysClosed(77) },
  { coupling: "portFwd", x: port, y: 260.1, orientation: "vertical", source: alwaysClosed(76) },
  { coupling: "portMid", x: port, y: 477.72, orientation: "vertical", source: sometimesOpen(75) },
  { coupling: "portAft", x: port, y: 645.26, orientation: "vertical", source: alwaysClosed(74) },
  { coupling: "stern", x: 258, y: stern, orientation: "horizontal", source: alwaysClosed(73) },
  {
    coupling: "starboardAft",
    x: starboard,
    y: 645.26,
    orientation: "vertical",
    source: alwaysClosed(72),
  },
  {
    coupling: "starboardMid",
    x: starboard,
    y: 478.37,
    orientation: "vertical",
    source: sometimesOpen(71),
  },
  {
    coupling: "starboardFwd",
    x: starboard,
    y: 258.11,
    orientation: "vertical",
    source: alwaysClosed(78),
  },
] as const satisfies readonly RingCouplingPlace[];

/** The ring's bus segments' names, as in the design, at the top left of each. */
export const RING_SEGMENT_LABELS = [
  { label: "PO5", x: 97.43, y: 39.81 },
  { label: "PO6", x: 463.38, y: 39.81 },
  { label: "PO1", x: 92.85, y: 594.99 },
  { label: "PO4", x: 474.52, y: 595.1 },
  { label: "PO2", x: 99.55, y: 864.63 },
  { label: "PO3", x: 463.04, y: 865.87 },
] as const;
