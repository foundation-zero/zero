<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** Level bars with their labels on the left and their values on the right. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('flex items-center gap-4', props.class)">
    <slot />
  </div>
</template>
