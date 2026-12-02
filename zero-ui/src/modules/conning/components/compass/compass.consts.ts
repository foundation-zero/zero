/** The dial's radius in the compass's own units; the drawing is 118 units wide, the dial 94. */
export const COMPASS_RADIUS = 47;

/** How far out the N, E, S and W letters sit, just outside the dial. */
export const COMPASS_LETTER_RADIUS = 54;

export const COMPASS_POINTS = [
  { point: "n", angle: 0 },
  { point: "e", angle: 90 },
  { point: "s", angle: 180 },
  { point: "w", angle: 270 },
] as const;

/** A tick on the rim every 45°. */
export const COMPASS_TICKS = [0, 45, 90, 135, 180, 225, 270, 315] as const;

/** Where a pointer ends, just inside the rim. */
export const COMPASS_POINTER_LENGTH = COMPASS_RADIUS - 2;
