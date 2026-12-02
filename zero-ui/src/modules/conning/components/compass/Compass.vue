<script setup lang="ts">
import { cn, tScoped } from "@common/lib/utils";
import { useId, type HTMLAttributes } from "vue";
import {
  COMPASS_LETTER_RADIUS,
  COMPASS_MINOR_TICKS,
  COMPASS_POINTS,
  COMPASS_RADIUS,
  COMPASS_TICKS,
} from "./compass.consts";
import { getCompassPoint } from "./compass.utils";

/**
 * A compass dial with north up. Draw pointers on it as children, at compass angles. Name it with an
 * `aria-label`.
 */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const gradientId = useId();

const getTickEnds = (angle: number) => {
  const outer = getCompassPoint(angle, COMPASS_RADIUS - 3);
  const inner = getCompassPoint(angle, COMPASS_RADIUS - 5.5);
  return { x1: outer.x, y1: outer.y, x2: inner.x, y2: inner.y };
};
const tickFadeId = useId();
const t = tScoped("conning.compass.points");
</script>

<template>
  <svg
    role="img"
    viewBox="-59 -59 118 118"
    :class="cn('size-29.5 overflow-visible', props.class)"
  >
    <defs>
      <linearGradient
        :id="gradientId"
        x1="0.3"
        y1="0"
        x2="0.7"
        y2="1"
      >
        <stop
          offset="0.12"
          stop-color="var(--foreground)"
          stop-opacity="0.3"
        />
        <stop
          offset="0.88"
          stop-color="var(--muted)"
          stop-opacity="0.3"
        />
      </linearGradient>
      <!-- The short ticks fade out towards the bottom right, as in the design. -->
      <linearGradient
        :id="tickFadeId"
        gradientUnits="userSpaceOnUse"
        :x1="-COMPASS_RADIUS"
        :y1="-COMPASS_RADIUS"
        :x2="COMPASS_RADIUS"
        :y2="COMPASS_RADIUS"
      >
        <stop
          offset="0.2"
          stop-color="var(--muted)"
          stop-opacity="0.6"
        />
        <stop
          offset="0.9"
          stop-color="var(--muted)"
          stop-opacity="0"
        />
      </linearGradient>
    </defs>

    <circle
      :r="COMPASS_RADIUS"
      class="fill-dull"
    />
    <circle
      :r="COMPASS_RADIUS"
      :fill="`url(#${gradientId})`"
    />
    <g
      :stroke="`url(#${tickFadeId})`"
      stroke-width="0.5"
    >
      <!-- Not rotated, so the fade stays fixed on the dial rather than turning with each tick. -->
      <line
        v-for="angle in COMPASS_MINOR_TICKS"
        :key="angle"
        v-bind="getTickEnds(angle)"
      />
    </g>
    <line
      v-for="angle in COMPASS_TICKS"
      :key="angle"
      :y1="-COMPASS_RADIUS + 3"
      :y2="-COMPASS_RADIUS + 7"
      :transform="`rotate(${angle})`"
      class="stroke-foreground"
    />
    <text
      v-for="{ point, angle } in COMPASS_POINTS"
      :key="point"
      v-bind="getCompassPoint(angle, COMPASS_LETTER_RADIUS)"
      text-anchor="middle"
      dominant-baseline="central"
      class="fill-foreground text-[8px] font-medium"
    >
      {{ t(point) }}
    </text>

    <slot />
  </svg>
</template>
