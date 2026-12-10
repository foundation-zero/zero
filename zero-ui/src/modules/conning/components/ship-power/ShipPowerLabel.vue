<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** Text placed on the widget's drawing, its top left corner at `x`, `y` in the design's units. */
const props = defineProps<{ x: number; y: number; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :class="cn('absolute', props.class)"
    :style="{ left: `${props.x}px`, top: `${props.y}px` }"
  >
    <slot />
  </span>
</template>
