<script setup lang="ts">
/** A circuit's flows: shown and animated while water flows through it. */
defineProps<{ flowing: boolean }>();
</script>

<template>
  <g
    class="transition-opacity duration-1000"
    :class="flowing ? 'flow animate-pulse' : 'opacity-0'"
    :style="{ '--flow-width': 2 }"
  >
    <slot />
  </g>
</template>

<style scoped>
g {
  will-change: opacity;
}

:deep(path) {
  stroke-width: var(--flow-width);
  will-change: stroke-width;
}

.flow :deep(path) {
  animation: flow 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}
</style>
