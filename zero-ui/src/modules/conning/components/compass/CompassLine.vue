<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { COMPASS_HEAD as head, COMPASS_POINTER_LENGTH as length } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * A dashed needle from the centre to a compass angle, such as the heading or a bearing. Colour it
 * with a text class.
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
    :class="cn('fill-current stroke-current', props.class)"
  >
    <line
      :y2="-(length - head.length)"
      stroke-dasharray="1 1"
    />
    <polygon
      :points="`0,${-length} ${-head.width / 2},${-length + head.length} ${head.width / 2},${-length + head.length}`"
      class="stroke-none"
    />
  </g>
</template>
