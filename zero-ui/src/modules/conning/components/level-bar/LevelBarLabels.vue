<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The row of labels under a level bar, each placed at its level. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('text-disabled-foreground relative h-2.5 text-[10px] leading-2.5', props.class)">
    <slot />
  </div>
</template>
