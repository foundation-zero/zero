/** Outlined lines stand apart; filled lines share one dull box, like the circuit loads. */
export const PROPERTY_LIST_VARIANTS = {
  outlined: "gap-0.5",
  filled: "bg-dull border-border-subtle gap-2 rounded-md border-y py-2",
} as const;

export const PROPERTY_LINE_VARIANTS = {
  outlined: "border-border-subtle rounded-md border py-px pr-0.5 pl-2",
  filled: "h-7 px-2",
} as const;

/** Small lines for the instrument cards; large ones for the panels, such as the weather. */
export const PROPERTY_LINE_SIZES = {
  default: "text-xs leading-3",
  lg: "h-8 rounded-lg px-2 py-0 text-base leading-7.5",
} as const;

export const PROPERTY_VALUE_SIZES = {
  default: "",
  lg: "font-semibold",
} as const;

export const PROPERTY_LABEL_VARIANTS = {
  outlined: "text-muted-foreground",
  filled: "text-foreground",
} as const;
