<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, type HTMLAttributes } from "vue";
import type { MeasuredValue } from "../conning-value";
import { LEVEL_BAR_GAP, LEVEL_BAR_SCALES, LEVEL_BAR_SIZES } from "./level-bar.consts";
import type { LevelBarScale, LevelBarSize } from "./level-bar.types";
import { getLevelBarSegments } from "./level-bar.utils";

/** A horizontal level from 0 to 1; the part below `reserve` shows in the reserve colours. */
const props = withDefaults(
  defineProps<{
    label: string;
    level: MeasuredValue;
    scale?: LevelBarScale;
    size?: LevelBarSize;
    reserve?: number;
    class?: HTMLAttributes["class"];
  }>(),
  { scale: "brand", size: "md", reserve: 0, class: undefined },
);

const segments = computed(() => getLevelBarSegments(props.level, props.reserve));
const gap = computed(() => (segments.value.reserve ? LEVEL_BAR_GAP : 0));
const isMeasured = computed(() => typeof props.level === "number");
</script>

<template>
  <div
    :role="isMeasured ? 'meter' : undefined"
    :aria-label="props.label"
    :aria-valuenow="isMeasured ? Math.round(segments.reserve + segments.fill) : undefined"
    :aria-valuemin="isMeasured ? 0 : undefined"
    :aria-valuemax="isMeasured ? 100 : undefined"
    :class="
      cn(
        'level-bar-track border-border relative w-full overflow-hidden rounded-full border-x',
        LEVEL_BAR_SIZES[props.size],
        props.class,
      )
    "
  >
    <div
      v-if="segments.reserve"
      class="absolute inset-y-0 left-0 rounded-full bg-linear-to-r"
      :class="LEVEL_BAR_SCALES[props.scale].reserve"
      :style="{ width: `${segments.reserve}%` }"
    />
    <div
      v-if="segments.fill"
      class="absolute inset-y-0 rounded-full bg-linear-to-r"
      :class="LEVEL_BAR_SCALES[props.scale].fill"
      :style="{
        left: `calc(${segments.reserve}% + ${gap}px)`,
        width: `calc(${segments.fill}% - ${gap}px)`,
      }"
    />
  </div>
</template>

<style scoped>
/* The empty part of the bar is hatched (design: "pattern/empty bar"). */
.level-bar-track {
  background:
    repeating-linear-gradient(
      135deg,
      color-mix(in oklch, var(--color-neutral-grey-300) 50%, transparent) 0 1px,
      transparent 1px 4px
    ),
    var(--disabled);
}
</style>
