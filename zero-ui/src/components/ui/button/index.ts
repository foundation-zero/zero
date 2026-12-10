import { cva, type VariantProps } from "class-variance-authority";

export { default as Button } from "./Button.vue";

export const buttonVariants = cva(
  "inline-flex shrink-0 cursor-pointer items-center justify-center gap-2 rounded-md text-sm font-medium whitespace-nowrap transition-all duration-250 outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:pointer-events-none aria-invalid:border-destructive aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4",
  {
    variants: {
      variant: {
        default:
          "bg-inverse text-inverse-foreground shadow-xs hover:bg-inverse-muted active:bg-brand disabled:bg-disabled disabled:text-disabled-foreground",
        secondary:
          "border border-border-subtle bg-muted text-muted-foreground shadow-xs hover:bg-border-subtle hover:text-foreground active:bg-background active:text-muted-foreground disabled:bg-disabled disabled:text-disabled-foreground",
        ghost:
          "text-muted-foreground hover:bg-border-subtle hover:text-foreground active:bg-background active:text-muted-foreground disabled:text-disabled-foreground",
        link: "!px-0 text-brand-dull underline underline-offset-4 hover:text-brand active:text-brand-dull/80 disabled:text-brand-muted",
        outline: "border border-border-subtle",
      },
      size: {
        default: "h-9 px-4 py-2 has-[>svg]:px-3",
        sm: "h-8 gap-1.5 rounded-md px-3 has-[>svg]:px-2.5",
        lg: "h-10 rounded-md px-6 has-[>svg]:px-4",
        icon: "size-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

export type ButtonVariants = VariantProps<typeof buttonVariants>;
