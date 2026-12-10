<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The values a row's bars show, on the right of the bars. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('flex flex-col items-end whitespace-nowrap text-foreground', props.class)">
    <slot />
  </div>
</template>
