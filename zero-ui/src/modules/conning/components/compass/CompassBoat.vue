<script setup lang="ts">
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
    <ellipse
      rx="6"
      ry="22"
      class="stroke-foreground fill-none"
    />
    <slot />
  </g>
</template>
