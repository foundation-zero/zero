<script setup lang="ts">
import { computed } from "vue";
import type { ShipPowerPoint } from "../ship-power.types";
import ShipPowerLine from "../ShipPowerLine.vue";
import { SOLAR_ICON as icon } from "./solar.consts";
import type { SolarArrayPlace } from "./solar.types";

/**
 * A solar array's converter below the ring: its icon, its top left corner at `icon`, its stub up to
 * the ring, and the dashed line from there on through `line` to its bimini.
 */
const props = defineProps<Pick<SolarArrayPlace, "icon" | "stub" | "line">>();

const points = computed((): ShipPowerPoint[] => [[props.stub.x, props.stub.from], ...props.line]);
</script>

<template>
  <g>
    <line
      :x1="props.stub.x"
      :x2="props.stub.x"
      :y1="props.stub.from"
      :y2="props.stub.to"
      stroke-width="2"
      stroke-linecap="square"
      class="stroke-muted-foreground"
    />
    <path
      :d="icon.path"
      :transform="`translate(${props.icon.x} ${props.icon.y})`"
      class="fill-brand"
    />
    <ShipPowerLine :points="points" />
  </g>
</template>
