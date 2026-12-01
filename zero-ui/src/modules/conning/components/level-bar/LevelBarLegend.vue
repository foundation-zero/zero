<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** Names the scales of the bars above it. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <ul :class="cn('flex gap-2', props.class)">
    <slot />
  </ul>
</template>
