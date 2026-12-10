<script setup lang="ts">
import { POWER_RING as ring } from "./power-ring.consts";

/**
 * The 700 VDC ring round the boat, without its couplings. Its lines end flush with the couplings
 * they break off at. Draw it under the hull.
 */
</script>

<template>
  <g
    :transform="`translate(${ring.x} ${ring.y})`"
    stroke-linecap="butt"
    stroke-linejoin="round"
    class="fill-none stroke-muted-foreground"
  >
    <path
      v-for="(line, index) in ring.lines"
      :key="index"
      :d="line.path"
      :stroke-width="line.width"
    />
  </g>
</template>
