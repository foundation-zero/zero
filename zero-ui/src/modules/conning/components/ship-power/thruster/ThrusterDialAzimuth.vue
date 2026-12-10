<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { THRUSTER_DIAL } from "./thruster.consts";

const { degree } = THRUSTER_DIAL;

/**
 * The azimuth in the middle of a thruster's disc: its number, put inside, centred, with a small
 * degree ring at its top right as designed. The ring shows only with an azimuth from the
 * `SensorValue` around it.
 */
const azimuth = getFieldValue<number>();
</script>

<template>
  <span
    class="absolute inset-0 flex items-center justify-center font-headers text-sm leading-4.5 font-semibold text-foreground"
  >
    <span class="relative">
      <slot />
      <svg
        v-if="typeof azimuth === 'number'"
        :viewBox="degree.viewBox"
        :style="{
          width: `${degree.size}px`,
          height: `${degree.size}px`,
          marginLeft: `${degree.gap}px`,
        }"
        class="absolute top-0 left-full overflow-visible"
        aria-hidden="true"
      >
        <circle
          :cx="degree.centre"
          :cy="degree.centre"
          :r="degree.radius"
          :stroke-width="degree.width"
          class="stroke-current"
          fill="none"
        />
      </svg>
    </span>
  </span>
</template>
