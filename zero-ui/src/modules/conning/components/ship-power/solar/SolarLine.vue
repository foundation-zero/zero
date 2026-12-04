<script setup lang="ts">
import { computed } from "vue";
import { SOLAR_LINE as line } from "./solar.consts";
import { toSvgPoints } from "./solar.utils";
import type { SolarPoint } from "./solar.types";

/** A dashed line through `points`, ending in a dot on the hull. */
const props = defineProps<{ points: readonly SolarPoint[] }>();

const end = computed(() => props.points[props.points.length - 1]);
</script>

<template>
  <g class="fill-disabled-foreground stroke-disabled-foreground">
    <polyline
      :points="toSvgPoints(props.points)"
      :stroke-width="line.width"
      :stroke-dasharray="line.dash"
      :stroke-dashoffset="line.dashOffset"
      fill="none"
    />
    <circle
      v-if="end"
      :cx="end[0]"
      :cy="end[1]"
      :r="line.dotRadius"
      stroke="none"
    />
  </g>
</template>
