import type { Ref } from "vue";
import type { SAIL_SELECTOR_VARIANTS } from "./sail-selector.consts";

export type SailSelectorVariant = keyof typeof SAIL_SELECTOR_VARIANTS;

export type SailSelectorContext = { variant: Ref<SailSelectorVariant> };
