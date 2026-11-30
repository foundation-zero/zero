/** Each scale fills from its low to its high colour; a reserve runs from destructive into the low. */
export const LEVEL_BAR_SCALES = {
  brand: {
    fill: "from-brand-dull via-brand-muted to-brand",
    reserve: "from-destructive-muted to-brand-dull",
  },
  netto: {
    fill: "from-energy-netto-low via-energy-netto-medium to-energy-netto-high",
    reserve: "from-destructive-muted to-energy-netto-low",
  },
  consumption: {
    fill: "from-energy-consumption-low via-energy-consumption-medium to-energy-consumption-high",
    reserve: "from-destructive-muted to-energy-consumption-low",
  },
  generation: {
    fill: "from-energy-generation-low via-energy-generation-medium to-energy-generation-high",
    reserve: "from-destructive-muted to-energy-generation-low",
  },
  heating: {
    fill: "from-heating-low via-heating-medium to-heating-high",
    reserve: "from-destructive-muted to-heating-low",
  },
} as const;

export const LEVEL_BAR_SIZES = {
  sm: "h-1",
  md: "h-2",
} as const;

// The gap between the reserve and the fill.
export const LEVEL_BAR_GAP = 2; // px
