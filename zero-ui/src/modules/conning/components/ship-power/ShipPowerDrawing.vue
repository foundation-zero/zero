<script setup lang="ts">
import { SHIP_POWER } from "./ship-power.consts";

/** The widget's drawing, in the design's units; draw the hull, the ring and the links inside it. */
</script>

<template>
  <svg
    :viewBox="`0 0 ${SHIP_POWER.width} ${SHIP_POWER.height}`"
    :width="SHIP_POWER.width"
    :height="SHIP_POWER.height"
    class="absolute inset-0"
    aria-hidden="true"
  >
    <slot />
  </svg>
</template>
