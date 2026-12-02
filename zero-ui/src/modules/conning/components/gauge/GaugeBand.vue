<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, useId, type HTMLAttributes } from "vue";
import { getCompassPoint } from "../compass";
import { getSectorPath } from "./gauge.utils";

/**
 * A coloured band on a gauge's scale, clockwise from compass angle `from` to `to`, that fades out
 * towards the `fades` end. Colour it with a text class.
 */
const props = withDefaults(
  defineProps<{
    from: number;
    to: number;
    inner: number;
    outer: number;
    fades: "from" | "to";
    class?: HTMLAttributes["class"];
  }>(),
  { class: undefined },
);

const fadeId = useId();

const path = computed(() => getSectorPath(props.from, props.to, props.inner, props.outer));
const fade = computed(() => {
  const radius = (props.inner + props.outer) / 2;
  const [faded, full] = props.fades === "from" ? [props.from, props.to] : [props.to, props.from];
  const start = getCompassPoint(full, radius);
  const end = getCompassPoint(faded, radius);
  return { x1: start.x, y1: start.y, x2: end.x, y2: end.y };
});
</script>

<template>
  <g :class="cn('stroke-background', props.class)">
    <linearGradient
      :id="fadeId"
      gradientUnits="userSpaceOnUse"
      v-bind="fade"
    >
      <stop stop-color="currentColor" />
      <stop
        offset="1"
        stop-color="currentColor"
        stop-opacity="0"
      />
    </linearGradient>
    <path
      :d="path"
      class="fill-background"
    />
    <path
      :d="path"
      :fill="`url(#${fadeId})`"
    />
  </g>
</template>
