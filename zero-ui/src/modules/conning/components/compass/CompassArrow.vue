<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { useId, type HTMLAttributes } from "vue";
import { COMPASS_HEAD as head, COMPASS_POINTER_LENGTH as length } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * A wind across the dial: it starts at the compass angle the wind comes from and points where it
 * blows, fading out towards where it comes from. Colour it with a text class.
 */
const props = withDefaults(
  defineProps<{ angle?: number | null; class?: HTMLAttributes["class"] }>(),
  { angle: undefined, class: undefined },
);

const angle = useCompassAngle(() => props.angle);
const fadeId = useId();
</script>

<template>
  <g
    v-if="angle !== undefined"
    :transform="`rotate(${angle})`"
    :class="cn('fill-current', props.class)"
  >
    <linearGradient
      :id="fadeId"
      gradientUnits="userSpaceOnUse"
      x1="0"
      x2="0"
      :y1="length"
      :y2="-length"
    >
      <stop stop-color="currentColor" />
      <stop
        offset="0.9"
        stop-color="currentColor"
        stop-opacity="0"
      />
    </linearGradient>
    <line
      :y1="-length"
      :y2="length - head.length"
      :stroke="`url(#${fadeId})`"
    />
    <polygon
      :points="`0,${length} ${-head.width / 2},${length - head.length} ${head.width / 2},${length - head.length}`"
    />
  </g>
</template>
