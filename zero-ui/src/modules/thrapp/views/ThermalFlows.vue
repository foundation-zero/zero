<script setup lang="ts">
import { HoverCard, HoverCardContent, HoverCardTrigger } from "@/components/ui/hover-card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { tScoped } from "@/modules/common/lib/utils";
import {
  BalanceHero,
  DateRange,
  Filters,
  FILTER_GROUPS,
  FlowExplore,
  FlowNodeId,
  FlowSankey,
  FlowTimeline,
  formatDateRange,
  HeaderFilters,
  JoinedToggle,
  layoutSankey,
  matchingHours,
  ModuleSankey,
  NO_FILTERS,
  NOW_HOUR,
  rangeHours,
  SCENARIO_CONDITIONS,
  SCENARIO_IDS,
  ScenarioId,
  SCENARIOS,
  summarise,
  TimePicker,
  TimeRange,
  TotalsBar,
  VIEWS,
} from "@/modules/thrapp/components/thermal-flows";
import { RiInformationLine } from "@remixicon/vue";
import { useIntersectionObserver } from "@vueuse/core";
import { computed, ref, useTemplateRef, watch } from "vue";

const t = tScoped("thrapp.views.thermalFlows");

const scenarioId = ref<ScenarioId>("sunnyAnchor");
const view = ref<(typeof VIEWS)[number]>("asset");
const sources = ref(true);
const timeRange = ref<TimeRange>("live");
const dates = ref<DateRange | null>(null);
// A demo of the header: the filters only change the hours the totals bar says match.
const filters = ref<Filters>(NO_FILTERS);
const highlight = ref<FlowNodeId[]>([]);
const cursorHour = ref(NOW_HOUR);

const scenario = computed(() => SCENARIOS[scenarioId.value]);
const summary = computed(() => summarise(scenario.value));
const layout = computed(() => layoutSankey(scenario.value));

// The data source picks the period: the real data is a week, the estimates are a moment.
watch(
  scenario,
  ({ period }) => {
    timeRange.value = period === "week" ? "week" : "live";
    dates.value = null;
    highlight.value = [];
  },
  { immediate: true },
);
watch(timeRange, () => (cursorHour.value = NOW_HOUR));

const status = computed(() => {
  if (timeRange.value === "live") {
    return undefined;
  }
  const range = dates.value ? formatDateRange(dates.value) : t(`totals.status.${timeRange.value}`);
  if (FILTER_GROUPS.every((group) => !filters.value[group].length)) {
    return range;
  }
  const total = rangeHours(timeRange.value, dates.value, NOW_HOUR);
  return t("filters.match", {
    range,
    hours: String(matchingHours(filters.value, total)),
    total: String(total),
  });
});

// The sub header casts a shadow once the page scrolls under it.
const top = useTemplateRef("top");
const stuck = ref(false);
useIntersectionObserver(top, ([entry]) => (stuck.value = !entry?.isIntersecting));

const kW = (value: number) => value.toFixed(1);
</script>

<template>
  <!-- Full bleed over the layout's padding, so the background glow reaches every edge. -->
  <div class="relative isolate -mx-4 -mt-4 flex flex-1 flex-col md:-m-6">
    <div
      class="pointer-events-none absolute inset-0 -z-10 overflow-hidden"
      aria-hidden="true"
    >
      <div
        class="absolute -top-40 -left-96 h-[48rem] w-[80rem] rounded-full bg-thermalflows-generation opacity-15 blur-[160px]"
      />
      <div
        class="absolute top-[30rem] left-1/3 h-[32rem] w-[56rem] rounded-full bg-thermalflows-capture opacity-5 blur-[160px]"
      />
      <div
        class="absolute -right-40 -bottom-40 h-[56rem] w-[80rem] rounded-full bg-thermalflows-use opacity-15 blur-[160px]"
      />
    </div>

    <div
      ref="top"
      class="absolute top-0 h-px w-full"
      aria-hidden="true"
    />
    <div
      class="sticky top-0 z-30 border-b border-border-subtle bg-background transition-shadow"
      :class="stuck && 'shadow-lg shadow-black/30'"
    >
      <div class="flex flex-wrap items-center justify-between gap-2 px-4 py-3 md:px-6">
        <TimePicker
          v-model="timeRange"
          v-model:dates="dates"
          class="max-sm:w-full"
        />
        <div class="flex flex-wrap items-center gap-2 max-sm:w-full">
          <HeaderFilters
            v-model="filters"
            :live="timeRange === 'live'"
            :conditions="SCENARIO_CONDITIONS[scenarioId]"
          />
          <Select v-model="scenarioId">
            <SelectTrigger
              size="sm"
              class="max-sm:w-full sm:min-w-64"
              :aria-label="t('data')"
            >
              <span class="mr-1 text-muted-foreground">{{ t("data") }}:</span>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem
                v-for="id in SCENARIO_IDS"
                :key="id"
                :value="id"
              >
                {{ t(`scenarios.${id}`) }}
              </SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>
      <TotalsBar
        :summary="summary"
        :range="timeRange"
        :status="status"
      />
    </div>

    <div class="flex flex-col gap-6 p-4 md:p-6">
      <BalanceHero
        :scenario="scenario"
        :summary="summary"
        :idle="layout.idle"
      />

      <section class="rounded-xl border border-border-subtle bg-card p-6">
        <header class="flex flex-wrap items-center justify-between gap-x-6 gap-y-2">
          <div class="flex flex-wrap items-center gap-x-6 gap-y-2">
            <h2 class="font-headers text-xl">{{ t("sankey.title") }}</h2>
            <JoinedToggle
              v-model="view"
              :label="t('views.label')"
              :options="VIEWS.map((value) => ({ value, label: t(`views.${value}`) }))"
            />
          </div>
          <div class="text-xs">
            <HoverCard :open-delay="100">
              <HoverCardTrigger as-child>
                <button
                  type="button"
                  class="flex items-center gap-1 rounded-md bg-muted px-2 py-0.5 outline-none focus-visible:ring-2 focus-visible:ring-brand"
                >
                  {{ t("balance.chip", { value: String(summary.balanceGap) }) }}
                  <RiInformationLine class="size-3.5" />
                </button>
              </HoverCardTrigger>
              <HoverCardContent class="w-96 text-sm leading-relaxed">
                <p>
                  {{
                    t("balance.info", {
                      heatIn: kW(summary.heatIn),
                      fromStorage: kW(summary.fromStorage),
                      stored: kW(summary.stored),
                      heatOut: kW(summary.heatOut),
                      unmeasured: kW(summary.unmeasured),
                    })
                  }}
                </p>
                <p class="mt-2 text-muted-foreground">{{ t("balance.scale") }}</p>
              </HoverCardContent>
            </HoverCard>
          </div>
        </header>
        <ModuleSankey
          v-if="view === 'module'"
          v-model:sources="sources"
          class="mt-4"
          :scenario="scenario"
          :highlight="highlight"
        />
        <FlowSankey
          v-else
          class="mt-4"
          :scenario="scenario"
          :highlight="highlight"
        />
      </section>

      <FlowExplore
        :key="scenarioId"
        v-model:highlight="highlight"
        :scenario="scenario"
      />

      <FlowTimeline
        v-model="cursorHour"
        :scenario="scenario"
        :range="timeRange"
      />

      <p class="text-xs text-muted-foreground">{{ t("prototypeNote") }}</p>
    </div>
  </div>
</template>
