<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, useId, type HTMLAttributes } from "vue";
import { COMPASS_POINTER_LENGTH as radius } from "./compass.consts";
import {
  getAngleBetween,
  getCompassPoint,
  useAnimatedAngle,
  useCompassAngle,
} from "./compass.utils";

/**
 * The sector between two compass angles, such as from the heading to a bearing: `from` to `angle`
 * (or else the value of the `SensorValue` around it), the short way round. Colour it with a text
 * class; it fills at half strength, fainter towards `from`.
 */
const props = withDefaults(
  defineProps<{
    from: number | null | undefined;
    angle?: number | null;
    class?: HTMLAttributes["class"];
  }>(),
  { angle: undefined, class: undefined },
);

const angle = useCompassAngle(() => props.angle);
const from = useAnimatedAngle(() => (typeof props.from === "number" ? props.from : undefined));
const fadeId = useId();

const sector = computed(() => {
  if (from.value === undefined || angle.value === undefined) return undefined;

  const start = getCompassPoint(from.value, radius);
  const end = getCompassPoint(angle.value, radius);
  const clockwise = getAngleBetween(from.value, angle.value) >= 0 ? 1 : 0;
  return {
    start,
    end,
    path: `M0 0 L${start.x} ${start.y} A${radius} ${radius} 0 0 ${clockwise} ${end.x} ${end.y} Z`,
  };
});
</script>

<template>
  <g
    v-if="sector"
    :class="cn('opacity-50', props.class)"
  >
    <linearGradient
      :id="fadeId"
      gradientUnits="userSpaceOnUse"
      :x1="sector.start.x"
      :y1="sector.start.y"
      :x2="sector.end.x"
      :y2="sector.end.y"
    >
      <stop
        stop-color="currentColor"
        stop-opacity="0.4"
      />
      <stop
        offset="1"
        stop-color="currentColor"
      />
    </linearGradient>
    <path
      :d="sector.path"
      :fill="`url(#${fadeId})`"
    />
  </g>
</template>
