<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { COMPASS_POINTER_LENGTH as length } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * A line through the dial at a compass angle, such as the heading. Colour it with a text class.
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
      :y2="length"
    />
  </g>
</template>
