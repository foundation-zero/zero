<script setup lang="ts">
/**
 * A circuit's flows: shown while water flows through it, with dashes running from the start of
 * each path to its end. Draw every path in the direction the water flows.
 */
defineProps<{ flowing: boolean }>();
</script>

<template>
  <g
    data-flow-circuit
    class="transition-opacity duration-1000"
    :class="flowing ? 'flow' : 'opacity-0'"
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
}

/* Paths with dashes of their own, such as a connecting circuit, keep them. */
.flow :deep(path:not([stroke-dasharray])) {
  stroke-dasharray: 10 4;
  animation: flow-direction 0.8s linear infinite;
}

@keyframes flow-direction {
  to {
    stroke-dashoffset: -14;
  }
}

@media (prefers-reduced-motion: reduce) {
  .flow :deep(path) {
    animation: none;
  }
}
</style>
