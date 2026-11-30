import type { Placeholder } from "@common/components/placeholder";

/** A measured value: missing while it has not arrived, a placeholder while it has no source. */
export type MeasuredValue = number | null | undefined | Placeholder;
