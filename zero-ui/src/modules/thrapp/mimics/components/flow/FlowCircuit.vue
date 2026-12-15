<script setup lang="ts">
import { usePreferredReducedMotion, useRafFn } from "@vueuse/core";
import { computed, ref, watchEffect } from "vue";
import { dropSpeed } from "./flow.utils";

/**
 * A circuit's flows: shown while water flows through it, as pipes filled with water with darker
 * drops running through them from the start of each path to its end, faster as more water flows. Draw
 * every path in the direction the water flows.
 */
const props = defineProps<{
  flowing: boolean;
  /** The circuit's flow rate in L/min, which sets the drops' speed. */
  rate?: number;
}>();

// The drops are moved frame by frame, so a change in speed doesn't make them jump.
const DROP_SPACING = 10;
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
      :style="{ '--flow-width': 2, '--flow-drop-offset': offset }"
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

/*
 * The drops take their flow's colour, darkened on its light high shades and lightened on its dark
 * low and medium shades, so they stand out without turning a dark flow black.
 */
.drops :deep(path) {
  filter: brightness(0.45) saturate(1.4);
  fill: none;
  stroke-linecap: round;
  stroke-dasharray: 2 8;
  stroke-dashoffset: var(--flow-drop-offset);
}

.drops
  :deep(:is([class*="flows-"], [class*="cooling-"]):is([class*="-low"], [class*="-medium"]) path),
.drops
  :deep(path:is([class*="flows-"], [class*="cooling-"]):is([class*="-low"], [class*="-medium"])) {
  filter: brightness(1.7) saturate(1.2);
}

/* Junction dots, and paths with dashes of their own such as a connecting circuit, carry no drops. */
.drops :deep(:is(circle, ellipse, rect)),
.drops :deep(path[stroke-dasharray]) {
  display: none;
}
</style>
