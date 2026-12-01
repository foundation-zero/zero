<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The bars of a row, each with the labels under it, stacked to fill the row. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('flex min-w-0 flex-1 flex-col gap-1', props.class)">
    <slot />
  </div>
</template>
