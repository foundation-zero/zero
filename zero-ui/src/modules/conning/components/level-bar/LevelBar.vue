<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { computed, type HTMLAttributes } from "vue";
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { LEVEL_BAR_GAP, LEVEL_BAR_SCALES, LEVEL_BAR_SIZES } from "./level-bar.consts";
import type { LevelBarScale, LevelBarSize } from "./level-bar.types";
import { getLevelBarSegments } from "./level-bar.utils";

/**
 * A horizontal level from 0 to 1; the part below `reserve` shows in the reserve colours. Like the
 * THRS field renderers, it shows `level` or else the value of the `SensorValue` around it, so a
 * placeholder source leaves it empty. `transform` turns a field's value into a level, such as watts
 * into a share of the maximum. It moves to a new level over a second. Name it with an `aria-label`.
 */
const props = withDefaults(
  defineProps<{
    level?: number | null;
    transform?: (value: number) => number;
    scale?: LevelBarScale;
    size?: LevelBarSize;
    reserve?: number;
    class?: HTMLAttributes["class"];
  }>(),
  {
    level: undefined,
    transform: undefined,
    scale: "brand",
    size: "md",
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
</script>

<template>
  <div
    :role="isMeasured ? 'meter' : undefined"
    :aria-valuenow="isMeasured ? Math.round(segments.reserve + segments.fill) : undefined"
    :aria-valuemin="isMeasured ? 0 : undefined"
    :aria-valuemax="isMeasured ? 100 : undefined"
    :class="
      cn(
        'level-bar-track border-border relative w-full overflow-hidden rounded-full border-x',
        '[--level-bar-hatch:var(--color-neutral-grey-500)] dark:[--level-bar-hatch:var(--color-neutral-grey-300)]',
        LEVEL_BAR_SIZES[props.size],
        props.class,
      )
    "
  >
    <!-- Both segments stay mounted at zero width, so a bar leaving empty also moves over a second. -->
    <div
      class="absolute inset-y-0 left-0 rounded-full bg-linear-to-r transition-[width] duration-1000 ease-out motion-reduce:transition-none"
      :class="LEVEL_BAR_SCALES[props.scale].reserve"
      :style="{ width: `${segments.reserve}%` }"
    />
    <div
      class="absolute inset-y-0 rounded-full bg-linear-to-r transition-[left,width] duration-1000 ease-out motion-reduce:transition-none"
      :class="LEVEL_BAR_SCALES[props.scale].fill"
      :style="{
        left: `calc(${segments.reserve}% + ${gap}px)`,
        width: `calc(${segments.fill}% - ${gap}px)`,
      }"
    />
  </div>
</template>

<style scoped>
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
