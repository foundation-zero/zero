<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { computed } from "vue";
import { Scenario } from "./thermal-flows.types";
import { replayPaths } from "./thermal-flows.utils";

const props = defineProps<{ scenario: Scenario }>();

/** Hours since the start of the period. */
const hour = defineModel<number>({ required: true });

const t = tScoped("thrapp.views.thermalFlows");

const WIDTH = 1000;
const HEIGHT = 56;
const SAMPLES = 96;
const MAX_KW = 35;

const hours = computed(() => (props.scenario.period === "week" ? 168 : 24));

const series = computed(() => {
  const points = Array.from({ length: SAMPLES + 1 }, (_, i) =>
    props.scenario.replay((i / SAMPLES) * hours.value),
  );
  return {
    heatIn: replayPaths(
      points.map((p) => p.heatIn),
      WIDTH,
      HEIGHT,
      MAX_KW,
    ),
    delivered: replayPaths(
      points.map((p) => p.delivered),
      WIDTH,
      HEIGHT,
      MAX_KW,
    ),
  };
});

const ticks = computed(() => {
  const count = props.scenario.period === "week" ? 7 : 4;
  return Array.from({ length: count + 1 }, (_, i) => (i * hours.value) / count);
});

const pad = (n: number) => String(n).padStart(2, "0");

const formatHour = (value: number) => {
  if (props.scenario.period !== "week") {
    const minutes = Math.round(value * 60);
    return `${pad(Math.floor(minutes / 60) % 24)}:${pad(minutes % 60)}`;
  }
  const days = Math.round((hours.value - value) / 24);
  return days ? t("replay.daysAgo", { days: String(days) }) : t("replay.now");
};
</script>

<template>
  <section class="flex items-center gap-4 rounded-xl border border-border-subtle bg-card px-5 py-3">
    <span class="text-sm">{{ t("replay.title") }}</span>
    <div class="relative min-w-0 flex-1">
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        preserveAspectRatio="none"
        class="h-14 w-full"
        aria-hidden="true"
      >
        <path
          :d="series.heatIn.area"
          fill="var(--thermalflows-generation)"
          fill-opacity="0.18"
        />
        <path
          :d="series.heatIn.line"
          fill="none"
          stroke="var(--thermalflows-generation)"
          stroke-width="1.5"
          vector-effect="non-scaling-stroke"
        />
        <path
          :d="series.delivered.area"
          fill="var(--thermalflows-use)"
          fill-opacity="0.18"
        />
        <path
          :d="series.delivered.line"
          fill="none"
          stroke="var(--thermalflows-use)"
          stroke-width="1.5"
          vector-effect="non-scaling-stroke"
        />
        <line
          :x1="(hour / hours) * WIDTH"
          :x2="(hour / hours) * WIDTH"
          y1="0"
          :y2="HEIGHT"
          stroke="var(--attention)"
          stroke-width="2"
          vector-effect="non-scaling-stroke"
        />
      </svg>
      <input
        v-model.number="hour"
        type="range"
        min="0"
        :max="hours"
        step="0.25"
        class="absolute inset-0 size-full cursor-ew-resize opacity-0"
        :aria-label="t('replay.title')"
        :aria-valuetext="t('replay.at', { time: formatHour(hour) })"
      />
      <div class="mt-1 flex justify-between text-[10px] text-muted-foreground tabular-nums">
        <span
          v-for="tick in ticks"
          :key="tick"
        >
          {{ formatHour(tick) }}
        </span>
      </div>
    </div>
    <div class="flex flex-col gap-1 text-xs text-muted-foreground">
      <span class="flex items-center gap-1">
        <span class="size-2 rounded-full bg-thermalflows-generation" />
        {{ t("replay.heatIn") }}
      </span>
      <span class="flex items-center gap-1">
        <span class="size-2 rounded-full bg-thermalflows-use" />
        {{ t("replay.delivered") }}
      </span>
    </div>
  </section>
</template>
