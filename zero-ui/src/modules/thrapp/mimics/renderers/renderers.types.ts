import { NumberFormatter } from "@/modules/common/lib/utils.ts";
import { HTMLAttributes } from "vue";

export type FieldRendererProps<T> = {
  value?: T;
  class?: HTMLAttributes["class"];
  format?: NumberFormatter;
  /** Formats the number with these options instead, as a whole number unless they set digits. */
  formatOptions?: Intl.NumberFormatOptions;
  transform?: (value: T) => T;
};
