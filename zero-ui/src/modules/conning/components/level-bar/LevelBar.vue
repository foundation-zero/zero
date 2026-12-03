<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, type HTMLAttributes } from "vue";
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import {
  LEVEL_BAR_GAP,
  LEVEL_BAR_ORIENTATIONS,
  LEVEL_BAR_SCALES,
  LEVEL_BAR_SIZES,
} from "./level-bar.consts";
import type {
  LevelBarFlow,
  LevelBarOrientation,
  LevelBarScale,
  LevelBarSize,
} from "./level-bar.types";
import { getLevelBarSegments } from "./level-bar.utils";

/**
 * A level from 0 to 1, filling from the left or, `vertical`, from the bottom; the part below
 * `reserve` shows in the reserve colours. Like the THRS field renderers, it shows `level` or else the value of the `SensorValue` around it, so a
 * placeholder source leaves it empty. `transform` turns a field's value into a level, such as watts
 * into a share of the maximum. It moves to a new level over a second. `flow` slides a sheen over the
 * fill, towards full while charging and towards empty while discharging. Name it with an `aria-label`.
 */
const props = withDefaults(
  defineProps<{
    level?: number | null;
    transform?: (value: number) => number;
    scale?: LevelBarScale;
    size?: LevelBarSize;
    orientation?: LevelBarOrientation;
    flow?: LevelBarFlow;
    reserve?: number;
    class?: HTMLAttributes["class"];
  }>(),
  {
    level: undefined,
    transform: undefined,
    scale: "brand",
    size: "md",
    orientation: "horizontal",
    flow: undefined,
    reserve: 0,
    class: undefined,
  },
);

const fieldValue = getFieldValue<number>();
const level = computed(() => {
  const value = props.level !== undefined ? props.level : fieldValue.value;
  return typeof value === "number" && props.transform ? props.transform(value) : value;
});
const segments = computed(() => getLevelBarSegments(level.value, props.reserve));
const gap = computed(() => (segments.value.reserve ? LEVEL_BAR_GAP : 0));
const isMeasured = computed(() => typeof level.value === "number");

const axis = computed(() => LEVEL_BAR_ORIENTATIONS[props.orientation]);
const reserveStyle = computed(() => ({ [axis.value.length]: `${segments.value.reserve}%` }));
const fillStyle = computed(() => ({
  [axis.value.start]: `calc(${segments.value.reserve}% + ${gap.value}px)`,
  [axis.value.length]: `calc(${segments.value.fill}% - ${gap.value}px)`,
}));
</script>

<template>
  <div
    :role="isMeasured ? 'meter' : undefined"
    :aria-valuenow="isMeasured ? Math.round(segments.reserve + segments.fill) : undefined"
    :aria-valuemin="isMeasured ? 0 : undefined"
    :aria-valuemax="isMeasured ? 100 : undefined"
    :class="
      cn(
        'level-bar-track border-border relative overflow-hidden rounded-full',
        axis.track,
        '[--level-bar-hatch:var(--color-neutral-grey-500)] dark:[--level-bar-hatch:var(--color-neutral-grey-300)]',
        LEVEL_BAR_SIZES[props.orientation][props.size],
        props.class,
      )
    "
  >
    <!-- Both segments stay mounted at zero width, so a bar leaving empty also moves over a second. -->
    <div
      class="absolute rounded-full duration-1000 ease-out motion-reduce:transition-none"
      :class="[axis.reserve, LEVEL_BAR_SCALES[props.scale].reserve]"
      :style="reserveStyle"
    />
    <div
      class="absolute overflow-hidden rounded-full duration-1000 ease-out motion-reduce:transition-none"
      :class="[axis.fill, LEVEL_BAR_SCALES[props.scale].fill]"
      :style="fillStyle"
    >
      <div
        v-if="props.flow === 'charging' || props.flow === 'discharging'"
        :class="[
          'level-bar-sheen',
          `level-bar-sheen--${props.orientation}`,
          `level-bar-sheen--${props.flow}`,
        ]"
      />
    </div>
  </div>
</template>

<style scoped>
/*
 * A light band slides over the fill, clipped by it, towards full while charging and towards
 * empty while discharging. It is left out for those who prefer reduced motion.
 */
.level-bar-sheen {
  position: absolute;
  animation: level-bar-sheen 2s linear infinite;
}

.level-bar-sheen--horizontal {
  inset-block: 0;
  left: 0;
  width: 50%;
  background: linear-gradient(to right, transparent, rgb(255 255 255 / 0.4), transparent);
  --level-bar-sheen-from: translateX(-100%);
  --level-bar-sheen-to: translateX(200%);
}

.level-bar-sheen--vertical {
  inset-inline: 0;
  top: 0;
  height: 50%;
  background: linear-gradient(to top, transparent, rgb(255 255 255 / 0.4), transparent);
  --level-bar-sheen-from: translateY(200%);
  --level-bar-sheen-to: translateY(-100%);
}

.level-bar-sheen--discharging {
  animation-direction: reverse;
}

@keyframes level-bar-sheen {
  from {
    transform: var(--level-bar-sheen-from);
  }
  to {
    transform: var(--level-bar-sheen-to);
  }
}

@media (prefers-reduced-motion: reduce) {
  .level-bar-sheen {
    display: none;
  }
}

/*
 * The empty part of the bar is hatched (design: "pattern/empty bar", grey-300 on dark). Light mode
 * hatches in a darker grey, since grey-300 is its disabled background.
 */
.level-bar-track {
  background:
    repeating-linear-gradient(
      135deg,
      color-mix(in oklch, var(--level-bar-hatch) 50%, transparent) 0 1px,
      transparent 1px 4px
    ),
    var(--disabled);
}
</style>
