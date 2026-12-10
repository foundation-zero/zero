/**
 * Each scale fills from its low to its high colour; a reserve runs from destructive into the low.
 * A legend swatch shows the scale by its high colour.
 */
export const LEVEL_BAR_SCALES = {
  brand: {
    fill: "from-brand-dull via-brand-muted to-brand",
    reserve: "from-destructive-muted to-brand-dull",
    swatch: "bg-brand",
  },
  netto: {
    fill: "from-energy-netto-low via-energy-netto-medium to-energy-netto-high",
    reserve: "from-destructive-muted to-energy-netto-low",
    swatch: "bg-energy-netto-high",
  },
  consumption: {
    fill: "from-energy-consumption-low via-energy-consumption-medium to-energy-consumption-high",
    reserve: "from-destructive-muted to-energy-consumption-low",
    swatch: "bg-energy-consumption-high",
  },
  generation: {
    fill: "from-energy-generation-low via-energy-generation-medium to-energy-generation-high",
    reserve: "from-destructive-muted to-energy-generation-low",
    swatch: "bg-energy-generation-high",
  },
  heating: {
    fill: "from-heating-low via-heating-medium to-heating-high",
    reserve: "from-destructive-muted to-heating-low",
    swatch: "bg-heating-high",
  },
} as const;

/** How thick the bar is, across its length. */
export const LEVEL_BAR_SIZES = {
  horizontal: { sm: "h-1", md: "h-2" },
  vertical: { sm: "w-1", md: "w-2" },
} as const;

/**
 * A horizontal bar fills from the left, a vertical one from the bottom: per orientation the style
 * that sizes a segment along the bar and the one that places it, and the classes of the track, its
 * reserve and its fill.
 */
export const LEVEL_BAR_ORIENTATIONS = {
  horizontal: {
    length: "width",
    start: "left",
    track: "w-full border-x",
    reserve: "inset-y-0 left-0 bg-linear-to-r transition-[width]",
    fill: "inset-y-0 bg-linear-to-r transition-[left,width]",
  },
  vertical: {
    length: "height",
    start: "bottom",
    track: "h-full border-y",
    reserve: "inset-x-0 bottom-0 bg-linear-to-t transition-[height]",
    fill: "inset-x-0 bg-linear-to-t transition-[bottom,height]",
  },
} as const;

export const LEVEL_BAR_GAP = 2; // px
