<script setup lang="ts">
import { cn } from "@common/lib/utils";

defineProps<{ orientation?: "horizontal" | "vertical"; size?: number; class?: string }>();
</script>

<template>
  <ul
    :class="[
      cn(
        'grid overflow-hidden rounded-md border border-primary/10 bg-background hover:cursor-pointer',
        $props.class,
      ),
      { 'divide-y': orientation === 'vertical', 'divide-x': orientation !== 'vertical' },
      `grid-cols-${size ?? 1}`,
    ]"
  >
    <slot />
  </ul>
</template>
