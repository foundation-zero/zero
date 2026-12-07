<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { NOW_HOUR } from "./thermal-flows.consts";
import { Scenario, TimelineTick, TimeRange } from "./thermal-flows.types";
import { profileAt, timelinePaths, timelineWindow } from "./thermal-flows.utils";

const props = defineProps<{ scenario: Scenario; range: TimeRange }>();

/** The moment the page shows, in hours from today 00:00. */
const cursor = defineModel<number>({ required: true });

const t = tScoped("thrapp.views.thermalFlows");
const { locale } = useI18n();

const WIDTH = 1000;
const HEIGHT = 64;
const SAMPLES_PER_HOUR = 4;
const MAX_KW = 35;

const frame = computed(() => timelineWindow(props.range, NOW_HOUR));
const span = computed(() => frame.value.to - frame.value.from);
const xOf = (hour: number) => (hour - frame.value.from) / span.value;

const series = computed(() => {
  const { from, dataUntil } = frame.value;
  const count = Math.round((dataUntil - from) * SAMPLES_PER_HOUR);
  const samples = Array.from({ length: count + 1 }, (_, i) => {
    const hour = from + i / SAMPLES_PER_HOUR;
    return { x: xOf(hour), ...profileAt(props.scenario, hour, NOW_HOUR) };
  });
  const paths = (key: "heatIn" | "delivered") =>
    timelinePaths(
      samples.map((s) => ({ x: s.x, value: s[key] })),
      WIDTH,
      HEIGHT,
      MAX_KW,
    );
  return [
    { key: "heatIn", color: "var(--thermalflows-generation)", ...paths("heatIn") },
    { key: "delivered", color: "var(--thermalflows-use)", ...paths("delivered") },
  ];
});

const pad = (n: number) => String(n).padStart(2, "0");
const clock = (hour: number) => {
  const minutes = Math.round((((hour % 24) + 24) % 24) * 60);
  return `${pad(Math.floor(minutes / 60) % 24)}:${pad(minutes % 60)}`;
};
const day = (hour: number) => {
  const date = new Date();
  date.setHours(0, 0, 0, 0);
  date.setDate(date.getDate() + Math.floor(hour / 24));
  return date.toLocaleDateString(locale.value, { weekday: "short", day: "numeric" });
};
const tickLabel = ({ at, label }: TimelineTick) => {
  if (label === "now") {
    return t("timeline.now");
  }
  if (label === "day") {
    return day(at);
  }
  // The end of today is 24:00, not the 00:00 that starts it.
  return at === frame.value.to && at % 24 === 0 && at > 0 ? "24:00" : clock(at);
};

// Edge ticks hug the edge instead of centring, so they stay inside the card.
const tickStyle = (at: number) => {
  const x = xOf(at);
  if (x <= 0.01) {
    return { left: "0" };
  }
  if (x >= 0.99) {
    return { right: "0" };
  }
  return { left: `${x * 100}%`, transform: "translateX(-50%)" };
};

const cursorLabel = computed(() =>
  props.range === "live" ? t("timeline.now") : clock(cursor.value),
);
</script>

<template>
  <section class="rounded-xl border border-border-subtle bg-card p-6">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="font-headers text-xl">{{ t("timeline.title") }}</h2>
      <div class="flex gap-4 text-xs text-muted-foreground">
        <span class="flex items-center gap-1.5">
          <span class="size-2 rounded-full bg-thermalflows-generation" />
          {{ t("timeline.heatIn") }}
        </span>
        <span class="flex items-center gap-1.5">
          <span class="size-2 rounded-full bg-thermalflows-use" />
          {{ t("timeline.delivered") }}
        </span>
      </div>
    </header>

    <div class="relative mt-6">
      <svg
        :viewBox="`0 0 ${WIDTH} ${HEIGHT}`"
        preserveAspectRatio="none"
        class="block h-16 w-full"
        aria-hidden="true"
      >
        <line
          x1="0"
          :x2="WIDTH"
          :y1="HEIGHT - 0.5"
          :y2="HEIGHT - 0.5"
          class="stroke-border"
          vector-effect="non-scaling-stroke"
        />
        <template
          v-for="line in series"
          :key="line.key"
        >
          <path
            :d="line.area"
            :fill="line.color"
            fill-opacity="0.18"
          />
          <path
            :d="line.line"
            fill="none"
            :stroke="line.color"
            stroke-width="1.5"
            vector-effect="non-scaling-stroke"
          />
        </template>
      </svg>

      <template v-if="frame.cursor !== undefined">
        <div
          class="pointer-events-none absolute -top-3 bottom-0 w-0.5 -translate-x-1/2 bg-attention"
          :style="{ left: `${xOf(cursor) * 100}%` }"
        />
        <span
          class="pointer-events-none absolute -top-6 text-xs whitespace-nowrap text-attention tabular-nums"
          :class="xOf(cursor) > 0.95 ? '-translate-x-full pr-2' : '-translate-x-1/2'"
          :style="{ left: `${xOf(cursor) * 100}%`, top: xOf(cursor) > 0.95 ? '0' : undefined }"
        >
          {{ cursorLabel }}
        </span>
      </template>

      <input
        v-if="range === 'today'"
        v-model.number="cursor"
        type="range"
        :min="frame.from"
        :max="frame.dataUntil"
        step="0.25"
        class="absolute inset-y-0 left-0 cursor-ew-resize opacity-0"
        :style="{ width: `${xOf(frame.dataUntil) * 100}%` }"
        :aria-label="t('timeline.title')"
        :aria-valuetext="clock(cursor)"
      />

      <div class="relative mt-2 h-3 text-[10px] text-muted-foreground tabular-nums">
        <span
          v-for="tick in frame.ticks"
          :key="`${tick.label}-${tick.at}`"
          class="absolute whitespace-nowrap"
          :style="tickStyle(tick.at)"
        >
          {{ tickLabel(tick) }}
        </span>
      </div>
    </div>
  </section>
</template>
