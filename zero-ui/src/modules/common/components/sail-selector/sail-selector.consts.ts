/**
 * Default is the Loads sail-set picker: light boxes per group, one toggle row per position.
 * Compact is the Conning's read-only sail set: plain groups and small chips.
 */
export const SAIL_SELECTOR_VARIANTS = {
  default: "flex gap-2 max-md:flex-col",
  compact: "flex flex-col gap-4",
} as const;

export const SAIL_SELECTOR_GROUP_VARIANTS = {
  default: "bg-inverse-muted rounded-xl p-4",
  compact: "flex flex-col gap-2",
} as const;

export const SAIL_SELECTOR_GROUP_LABEL_VARIANTS = {
  default: "text-inverse-foreground text-xl font-semibold",
  compact: "font-ui! text-foreground text-base leading-3 font-medium",
} as const;

export const SAIL_SELECTOR_POSITION_VARIANTS = {
  default: "-mx-4 flex flex-nowrap gap-2 p-4",
  compact: "flex flex-wrap gap-2",
} as const;

/** A set sail is filled; the others are outlined and dimmed. */
export const SAIL_SELECTOR_ITEM_VARIANTS = {
  default: "",
  compact:
    "border-disabled-foreground text-disabled-foreground data-[state=on]:border-brand-dull data-[state=on]:bg-brand-dull data-[state=on]:text-foreground rounded-lg border p-[7px] text-sm leading-2.5 font-medium whitespace-nowrap",
} as const;
