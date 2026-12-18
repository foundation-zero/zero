<script setup lang="ts">
import { getCompassPoint } from "../compass";

/** A number on a gauge's scale, centred at a compass angle and a distance from the centre. */
const props = defineProps<{ angle: number; radius: number }>();

const point = getCompassPoint(props.angle, props.radius);
</script>

<template>
  <text
    v-bind="point"
    text-anchor="middle"
    dominant-baseline="central"
    class="fill-muted-foreground text-2xs"
  >
    <slot />
  </text>
</template>
