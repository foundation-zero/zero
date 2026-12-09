<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** Says what each colour in the drawing above it stands for. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <ul :class="cn('flex gap-2 text-foreground', props.class)">
    <slot />
  </ul>
</template>
