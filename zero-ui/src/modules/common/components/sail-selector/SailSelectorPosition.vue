<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SAIL_SELECTOR_POSITION_VARIANTS } from "./sail-selector.consts";
import { injectSailSelectorContext } from "./sail-selector.utils";

/** The sails that fit one position, such as the main or the fore inner stay. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant } = injectSailSelectorContext();
</script>

<template>
  <div
    data-slot="sail-selector-position"
    :class="cn(SAIL_SELECTOR_POSITION_VARIANTS[variant], props.class)"
  >
    <slot />
  </div>
</template>
