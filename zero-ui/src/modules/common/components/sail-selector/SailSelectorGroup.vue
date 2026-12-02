<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SAIL_SELECTOR_GROUP_VARIANTS } from "./sail-selector.consts";
import { injectSailSelectorContext } from "./sail-selector.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant } = injectSailSelectorContext();
</script>

<template>
  <div
    data-slot="sail-selector-group"
    :data-variant="variant"
    :class="cn(SAIL_SELECTOR_GROUP_VARIANTS[variant], props.class)"
  >
    <slot />
  </div>
</template>

<style lang="css">
@reference "@/assets/index.css";

[data-slot="sail-selector-group"][data-variant="default"] > [data-slot="sail-selector-position"] {
  &:nth-of-type(n + 2) {
    @apply border-inverse-border-subtle border-t;
  }

  &:last-of-type {
    @apply pb-0;
  }
}
</style>
