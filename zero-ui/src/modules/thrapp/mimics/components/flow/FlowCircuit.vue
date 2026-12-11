<script setup lang="ts">
/**
 * A circuit's flows: shown while water flows through it, as pipes filled with water with drops
 * running through them from the start of each path to its end. Draw every path in the direction
 * the water flows.
 */
defineProps<{ flowing: boolean }>();
</script>

<template>
  <g
    data-flow-circuit
    class="transition-opacity duration-1000"
    :class="flowing ? 'flow' : 'opacity-0'"
  >
    <g
      data-flow-water
      :style="{ '--flow-width': 3 }"
    >
      <slot />
    </g>
    <g
      class="drops"
      :style="{ '--flow-width': 1.5 }"
    >
      <slot />
    </g>
  </g>
</template>

<style scoped>
g {
  will-change: opacity;
}

:deep(path) {
  stroke-width: var(--flow-width);
}

.drops :deep(path) {
  stroke: white;
  stroke-opacity: 0.85;
  stroke-linecap: round;
  stroke-dasharray: 0.1 9;
}

.flow .drops :deep(path) {
  animation: flow-drops 0.45s linear infinite;
}

/* Paths with dashes of their own, such as a connecting circuit, carry no drops. */
.drops :deep(path[stroke-dasharray]) {
  display: none;
}

@keyframes flow-drops {
  to {
    stroke-dashoffset: -9.1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .flow .drops :deep(path) {
    animation: none;
  }
}
</style>
