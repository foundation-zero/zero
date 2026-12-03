<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A value on a small dark chip, centred on `x` with its top at `y` in the design's units. */
const props = defineProps<{ x: number; y: number; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :class="
      cn(
        'bg-dull text-foreground absolute -translate-x-1/2 rounded-[2px] p-1 text-sm leading-2.5 font-medium whitespace-nowrap',
        props.class,
      )
    "
    :style="{ left: `${props.x}px`, top: `${props.y}px` }"
  >
    <slot />
  </span>
</template>
