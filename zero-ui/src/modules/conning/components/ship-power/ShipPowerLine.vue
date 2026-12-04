<script setup lang="ts">
import { computed } from "vue";
import { SHIP_POWER_LINE as line } from "./ship-power.consts";
import type { ShipPowerPoint } from "./ship-power.types";
import { toSvgPoints } from "./ship-power.utils";

/**
 * A dashed line through `points`, from a battery bank or a solar array to the boat, ending in a dot
 * on the hull.
 */
const props = defineProps<{ points: readonly ShipPowerPoint[] }>();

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
