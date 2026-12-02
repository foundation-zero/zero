<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";

/**
 * The mast base loads: a drawing with the labels placed on it. It is 312 wide as designed, 2 px more
 * than the card's content, so it runs into the card's padding.
 */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="cn('relative', props.class)"
    :style="{ height: `${loads.height}px` }"
  >
    <slot />
  </div>
</template>
