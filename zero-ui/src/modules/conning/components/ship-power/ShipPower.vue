<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { useElementSize } from "@vueuse/core";
import { computed, useTemplateRef, type HTMLAttributes } from "vue";
import { SHIP_POWER } from "./ship-power.consts";
import { getShipPowerScale } from "./ship-power.utils";

/**
 * The Ship Power widget: the boat, its power ring and its batteries, drawn in the design's 591 × 996
 * and scaled as a whole to fit the space it gets, centred, never taller than that space. Its parts
 * are placed in the design's units; put a `ShipPowerDrawing` and any labels inside.
 */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const space = useTemplateRef<HTMLElement>("space");
const { width, height } = useElementSize(space);

const scale = computed(() => getShipPowerScale(width.value, height.value));
const offset = computed(() => ({
  x: (width.value - SHIP_POWER.width * scale.value) / 2,
  y: (height.value - SHIP_POWER.height * scale.value) / 2,
}));
</script>

<template>
  <div
    ref="space"
    :class="cn('relative min-h-0 min-w-0 overflow-hidden', props.class)"
  >
    <div
      class="absolute top-0 left-0 origin-top-left"
      :style="{
        width: `${SHIP_POWER.width}px`,
        height: `${SHIP_POWER.height}px`,
        transform: `translate(${offset.x}px, ${offset.y}px) scale(${scale})`,
      }"
    >
      <slot />
    </div>
  </div>
</template>
