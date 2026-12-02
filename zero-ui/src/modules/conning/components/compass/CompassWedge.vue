<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { COMPASS_POINTER_LENGTH as length } from "./compass.consts";
import { useCompassAngle } from "./compass.utils";

/**
 * A wedge from the centre towards a compass angle, such as a bearing. Colour it with a text class.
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
    <polygon
      :points="`0,0 -5,${-length} 5,${-length}`"
      class="fill-current stroke-none opacity-70"
    />
  </g>
</template>
