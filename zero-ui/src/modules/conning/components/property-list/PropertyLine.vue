<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A label and its value on one outlined line. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="
      cn(
        'border-border-subtle flex items-center gap-6 rounded-md border py-0.5 pr-0.5 pl-2 text-xs leading-3',
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
