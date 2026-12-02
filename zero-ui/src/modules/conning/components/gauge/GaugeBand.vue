<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, useId, type HTMLAttributes } from "vue";
import type { GaugeFade } from "./gauge.types";
import { getSectorPath } from "./gauge.utils";

/**
 * A coloured band on a gauge's scale, clockwise from compass angle `from` to `to`, that fades from
 * full colour to transparent along `fade`. Colour it with a text class.
 */
const props = withDefaults(
  defineProps<{
    from: number;
    to: number;
    inner: number;
    outer: number;
    fade: GaugeFade;
    class?: HTMLAttributes["class"];
  }>(),
  { class: undefined },
);

const fadeId = useId();

const path = computed(() => getSectorPath(props.from, props.to, props.inner, props.outer));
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
