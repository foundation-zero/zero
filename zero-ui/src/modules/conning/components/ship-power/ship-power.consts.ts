/**
 * The Ship Power widget as designed: 591 × 996, the boat seen from above in the middle, the power
 * ring around it and the battery banks on the sides. Its parts are placed in these units.
 */
export const SHIP_POWER = { width: 591, height: 996 } as const;

/** A dashed line as designed: 1 wide, dashes and gaps of 4, ending in a dot on the hull. */
export const SHIP_POWER_LINE = { width: 1, dash: 4, dashOffset: 2, dotRadius: 2.67 } as const;
