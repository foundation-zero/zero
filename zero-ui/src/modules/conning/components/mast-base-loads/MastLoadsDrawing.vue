<script setup lang="ts">
import { MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";

/** The drawing, between a border at the top and the bottom; draw the boat and loads inside it. */
</script>

<template>
  <svg
    :viewBox="`0 0 ${loads.width} ${loads.height}`"
    :width="loads.width"
    :height="loads.height"
    class="stroke-border-subtle absolute top-0 left-0"
    aria-hidden="true"
  >
    <line
      :x2="loads.width"
      y1="0.5"
      y2="0.5"
    />
    <line
      :x2="loads.width"
      :y1="loads.height - 0.5"
      :y2="loads.height - 0.5"
    />
    <slot />
  </svg>
</template>
