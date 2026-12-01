/** Outlined lines stand apart; filled lines share one dull box, like the circuit loads. */
export const PROPERTY_LIST_VARIANTS = {
  outlined: "gap-0.5",
  filled: "bg-dull border-border-subtle gap-2 rounded-md border-y py-2",
} as const;

export const PROPERTY_LINE_VARIANTS = {
  outlined: "border-border-subtle rounded-md border py-0.5 pr-0.5 pl-2",
  filled: "h-7 px-2",
} as const;

export const PROPERTY_LABEL_VARIANTS = {
  outlined: "text-muted-foreground",
  filled: "text-foreground",
} as const;
