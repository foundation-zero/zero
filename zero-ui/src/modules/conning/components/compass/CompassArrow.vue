<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { COMPASS_POINTER_LENGTH as length } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * A wind across the dial: it starts at the compass angle the wind comes from and points where it blows. Colour it with a text class.
 */
const props = withDefaults(
  defineProps<{ angle?: number | null; class?: HTMLAttributes["class"] }>(),
  { angle: undefined, class: undefined },
);

const angle = useCompassAngle(() => props.angle);
</script>

<template>
  <g
    v-if="angle !== undefined"
    :transform="`rotate(${angle})`"
    :class="cn('stroke-current', props.class)"
  >
    <line
      :y1="-length"
      :y2="length - 5"
      stroke-width="1.5"
    />
    <polygon
      :points="`0,${length} -3.5,${length - 7} 3.5,${length - 7}`"
      class="fill-current stroke-none"
    />
  </g>
</template>
