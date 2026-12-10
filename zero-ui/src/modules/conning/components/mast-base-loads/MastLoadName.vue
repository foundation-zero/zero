<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dt :class="cn('text-sm leading-3.5 font-medium text-foreground', props.class)">
    <slot />
  </dt>
</template>
