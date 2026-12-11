<script setup lang="ts">
import { usePreferredReducedMotion, useRafFn } from "@vueuse/core";
import { computed, ref, watchEffect } from "vue";
import { dropSpeed } from "./flow.utils";

/**
 * A circuit's flows: shown while water flows through it, as pipes filled with water with drops
 * running through them from the start of each path to its end, faster as more water flows. Draw
 * every path in the direction the water flows.
 */
const props = defineProps<{
  flowing: boolean;
  /** The circuit's flow rate in L/min, which sets the drops' speed. */
  rate?: number;
}>();

// The drops are moved frame by frame, so a change in speed doesn't make them jump.
const DROP_SPACING = 9.1;
const offset = ref(0);
const speed = computed(() => dropSpeed(props.rate));
const reducedMotion = usePreferredReducedMotion();

const { pause, resume } = useRafFn(
  ({ delta }) => {
    offset.value = (offset.value - (speed.value * delta) / 1000) % DROP_SPACING;
  },
  { immediate: false },
);

watchEffect(() => (props.flowing && reducedMotion.value !== "reduce" ? resume() : pause()));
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
      :style="{ '--flow-width': 1.5, '--flow-drop-offset': offset }"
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
  stroke-dashoffset: var(--flow-drop-offset);
}

/* Paths with dashes of their own, such as a connecting circuit, carry no drops. */
.drops :deep(path[stroke-dasharray]) {
  display: none;
}
</style>
