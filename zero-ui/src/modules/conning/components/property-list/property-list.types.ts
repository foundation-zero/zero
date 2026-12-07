import type { PROPERTY_LINE_SIZES, PROPERTY_LIST_VARIANTS } from "./property-list.consts";

export type PropertyListVariant = keyof typeof PROPERTY_LIST_VARIANTS;
export type PropertyListSize = keyof typeof PROPERTY_LINE_SIZES;
