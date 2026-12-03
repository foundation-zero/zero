<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";

/**
 * The azimuth in the middle of a thruster's disc: its number, put inside, centred, with a small
 * degree ring at its top right as designed. The ring shows only with an azimuth from the
 * `SensorValue` around it.
 */
const azimuth = getFieldValue<number>();
</script>

<template>
  <span
    class="text-foreground font-headers absolute inset-0 flex items-center justify-center text-sm leading-4.5 font-semibold"
  >
    <span class="relative">
      <slot />
      <svg
        v-if="typeof azimuth === 'number'"
        viewBox="0 0 2.53 2.53"
        class="absolute top-0 left-full ml-[0.77px] size-[2.46px] overflow-visible"
        aria-hidden="true"
      >
        <circle
          cx="1.265"
          cy="1.265"
          r="0.93"
          stroke-width="0.67"
          class="stroke-current"
          fill="none"
        />
      </svg>
    </span>
  </span>
</template>
