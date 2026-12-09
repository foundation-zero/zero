<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { toRef, type HTMLAttributes } from "vue";
import { SAIL_SELECTOR_VARIANTS } from "./sail-selector.consts";
import type { SailSelectorVariant } from "./sail-selector.types";
import { provideSailSelectorContext } from "./sail-selector.utils";

/** The sails per position, grouped by mast: to pick a sail set, or to show the one that is set. */
const props = withDefaults(
  defineProps<{ variant?: SailSelectorVariant; class?: HTMLAttributes["class"] }>(),
  { variant: "default", class: undefined },
);

provideSailSelectorContext({ variant: toRef(props, "variant") });
</script>

<template>
  <div :class="cn(SAIL_SELECTOR_VARIANTS[props.variant], props.class)">
    <slot />
  </div>
</template>
