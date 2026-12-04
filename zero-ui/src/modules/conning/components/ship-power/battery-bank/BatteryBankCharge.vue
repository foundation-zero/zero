<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A bank's state of charge in figures; put its renderer inside. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span :class="cn('text-sm leading-2.5 font-semibold text-foreground', props.class)">
    <slot />
  </span>
</template>
