<script setup lang="ts">
import { COMPASS_HULL as hull } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * The boat on the compass, turned to its heading: `heading` or else the value of the `SensorValue`
 * around it. Pointers inside it are drawn relative to the boat, such as the apparent wind; without
 * a heading, none of it is drawn.
 */
const props = withDefaults(defineProps<{ heading?: number | null }>(), { heading: undefined });

const heading = useCompassAngle(() => props.heading);
</script>

<template>
  <g
    v-if="heading !== undefined"
    :transform="`rotate(${heading})`"
  >
    <path
      :d="hull.path"
      :transform="`rotate(-90) translate(${-hull.length / 2} ${-hull.beam / 2})`"
      stroke-width="0.5"
      class="fill-dull stroke-brand"
    />
    <slot />
  </g>
</template>
