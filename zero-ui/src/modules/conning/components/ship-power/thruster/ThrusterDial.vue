<script setup lang="ts">
import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { computed, toRef } from "vue";
import { THRUSTER_DIAL as dial, THRUSTER_DIAL_TONES } from "./thruster.consts";
import { provideThrusterDialContext, useThrusterMode } from "./thruster.utils";

/**
 * A thruster's dial, its top left corner at `x`, `y`: a rim and ticks round its disc and pod. Reads the
 * thruster's mode from the `SensorValue` around it and colours its fill and pod by it; its fill
 * and pod show the power as a share of `maxPower`. Name it with an `aria-label`.
 */
const props = defineProps<{ x: number; y: number; maxPower: number }>();

const mode = useThrusterMode();
provideThrusterDialContext({
  tone: computed(() => THRUSTER_DIAL_TONES[mode.value ?? ThrsControlPcsMode.Off]),
  maxPower: toRef(props, "maxPower"),
});
</script>

<template>
  <div
    role="group"
    class="absolute"
    :data-mode="mode"
    :style="{
      left: `${props.x}px`,
      top: `${props.y}px`,
      width: `${dial.size}px`,
      height: `${dial.size}px`,
    }"
  >
    <svg
      :viewBox="dial.viewBox"
      class="absolute inset-0 size-full"
      aria-hidden="true"
    >
      <circle
        :cx="dial.centre"
        :cy="dial.centre"
        :r="dial.rim.radius"
        :stroke-width="dial.rim.width"
        class="fill-background stroke-brand"
      />
      <circle
        :cx="dial.centre"
        :cy="dial.centre"
        :r="dial.ticks.radius"
        :stroke-width="dial.ticks.width"
        :stroke-dasharray="dial.ticks.dash"
        class="fill-none stroke-brand"
      />
    </svg>
    <slot />
  </div>
</template>
