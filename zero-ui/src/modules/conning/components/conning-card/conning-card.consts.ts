// The design's fill for every card: a faint background-to-brand gradient over muted.
export const CONNING_CARD_CLASS =
  "bg-muted bg-linear-to-b from-background/10 to-brand/10 border-border flex flex-col border";

/** The panels (Energy, Sailing) are large cards; the instruments and thrusters are default. */
export const CONNING_CARD_SIZES = {
  default: "gap-2 rounded-md p-2 backdrop-blur-[2px]",
  lg: "gap-8 overflow-hidden rounded-2xl p-6 backdrop-blur-[24px]",
} as const;

export const CONNING_CARD_TITLE_SIZES = {
  default: "font-ui! text-muted-foreground text-center text-sm leading-3.5 font-bold",
  lg: "flex items-center gap-1 text-xl leading-6 font-semibold [&>svg]:size-6 [&>svg]:shrink-0",
} as const;
