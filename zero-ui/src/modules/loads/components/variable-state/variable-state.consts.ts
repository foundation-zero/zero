import { cva } from "class-variance-authority";

export const variableStateVariants = cva("relative inline-flex justify-center transition-colors", {
  variants: {
    state: {
      unknown: "text-disabled-foreground",
      neutral: "text-foreground",
      alarm: "text-destructive",
      warning: "text-warning",
    },
    size: {
      xl: "items-baseline text-5xl leading-[4rem] font-semibold [&>[data-slot='load-value']]:font-headers",
      lg: "text-xl font-medium",
      sm: "text-sm font-medium",
    },
  },
  defaultVariants: {
    state: "unknown",
    size: "lg",
  },
});
