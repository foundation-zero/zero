<script setup lang="ts">
import { THRUSTER_DIAL as dial } from "./thruster.consts";
import { toDialPercent } from "./thruster.utils";

/** The dark disc in a thruster's dial, edged in orange to port and green to starboard. */
const offset = toDialPercent(dial.disc.offset);
const diameter = toDialPercent(dial.disc.radius * 2);
</script>

<template>
  <div
    class="absolute overflow-hidden rounded-full bg-muted"
    :style="{ left: offset, top: offset, width: diameter, height: diameter }"
  >
    <slot />
    <svg
      :viewBox="dial.disc.viewBox"
      class="absolute inset-0 size-full"
      fill="none"
      :stroke-width="dial.edges.width"
      aria-hidden="true"
    >
      <path
        :d="dial.edges.port"
        class="stroke-accent-a-500 [stroke-opacity:0.4]"
      />
      <path
        :d="dial.edges.starboard"
        class="stroke-constructive [stroke-opacity:0.4]"
      />
    </svg>
  </div>
</template>
