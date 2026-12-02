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

/** A long tick on the rim every 45°, and four short ones evenly in between (every 9°). */
export const COMPASS_TICKS = [0, 45, 90, 135, 180, 225, 270, 315] as const;
export const COMPASS_MINOR_TICKS = Array.from({ length: 40 }, (_, i) => i * 9).filter(
  (angle) => angle % 45 !== 0,
);

/** Where a pointer ends, inside the rim, as in the design. */
export const COMPASS_POINTER_LENGTH = 42;

/** The size of a pointer's head. */
export const COMPASS_HEAD = { length: 5.75, width: 5.25 };

/**
 * The boat's hull as drawn in the design: 45 long and 7.66 wide, lying along x with its bow at
 * x = 45. The boat turns it to point north.
 */
export const COMPASS_HULL = {
  length: 45.0254,
  beam: 7.65775,
  path: "M0.25 3.82887C0.25 4.24531 0.381328 4.6332 0.489001 4.86513C0.535152 4.96454 0.628293 5.03114 0.73496 5.05633C7.68261 6.69736 13.7886 7.40775 19.7545 7.40775C28.5595 7.40775 38.7891 5.37765 44.2298 4.06947C44.605 3.97925 44.7754 3.94917 44.7754 3.82887C44.7754 3.70857 44.605 3.6785 44.2298 3.58828C38.7891 2.2801 28.5595 0.25 19.7545 0.25C13.7886 0.25 7.68261 0.960385 0.73496 2.60141L0.617972 2.62912C0.586304 2.63663 0.558712 2.65626 0.543181 2.68466C0.43203 2.88789 0.25 3.33859 0.25 3.82887Z",
};
