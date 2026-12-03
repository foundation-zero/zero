/** The ring's couplings, named by where they sit. */
export type RingCouplingName =
  | "bow"
  | "portFwd"
  | "portMid"
  | "portAft"
  | "stern"
  | "starboardAft"
  | "starboardMid"
  | "starboardFwd";

/** Where a ring coupling sits, its top left corner at `x`, `y`, and which way it lies. */
export interface RingCouplingPlace {
  coupling: RingCouplingName;
  x: number;
  y: number;
  orientation: "vertical" | "horizontal";
}
