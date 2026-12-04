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
  FlowExplore,
  FlowNodeId,
  FlowSankey,
  JoinedToggle,
  layoutSankey,
  LEGEND_ROLES,
  ReplayStrip,
  ROLE_COLOR,
  SCENARIO_IDS,
  ScenarioId,
  SCENARIOS,
  summarise,
  TIME_RANGES,
  VIEWS,
} from "@/modules/thrapp/components/thermal-flows";
import { RiInformationLine } from "@remixicon/vue";
import { computed, ref, watch } from "vue";

const t = tScoped("thrapp.views.thermalFlows");

const scenarioId = ref<ScenarioId>("sunnyAnchor");
const view = ref<(typeof VIEWS)[number]>("asset");
const timeRange = ref<(typeof TIME_RANGES)[number]>("live");
const highlight = ref<FlowNodeId[]>([]);
const replayHour = ref(13);

const scenario = computed(() => SCENARIOS[scenarioId.value]);
const summary = computed(() => summarise(scenario.value));
const layout = computed(() => layoutSankey(scenario.value));

// The data source picks the period: the real data is a week, the estimates are a moment.
watch(
  scenario,
  ({ period }) => {
    timeRange.value = period === "week" ? "week" : "live";
    replayHour.value = period === "week" ? 168 : 13;
    highlight.value = [];
  },
  { immediate: true },
);

const kW = (value: number) => value.toFixed(1);
</script>

<template>
  <div class="mx-auto flex w-full max-w-[120rem] flex-col gap-5 pb-6">
    <header class="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 class="font-headers text-3xl">{{ t("title") }}</h1>
        <p class="text-sm text-muted-foreground">
          {{
            t("subtitle", {
              period: t(`periods.${scenario.period}`),
              scenario: t(`scenarios.${scenarioId}`),
            })
          }}
        </p>
      </div>
      <div class="flex flex-wrap items-center gap-2">
        <JoinedToggle
          v-model="view"
          :label="t('views.asset')"
          :options="VIEWS.map((value) => ({ value, label: t(`views.${value}`) }))"
        />
        <JoinedToggle
          v-model="timeRange"
          :label="t('timeRanges.live')"
          :options="TIME_RANGES.map((value) => ({ value, label: t(`timeRanges.${value}`) }))"
        />
        <Select v-model="scenarioId">
          <SelectTrigger
            size="sm"
            class="min-w-64"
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
    </header>

    <p
      class="rounded-md border border-dashed border-border px-3 py-2 text-xs text-muted-foreground"
    >
      {{ t("prototypeNote") }}
    </p>

    <BalanceHero
      :scenario="scenario"
      :summary="summary"
      :idle="layout.idle"
    />

    <section class="flex flex-col gap-2">
      <div class="flex flex-wrap items-center justify-between gap-3 text-xs">
        <div class="flex flex-wrap items-center gap-3">
          <HoverCard :open-delay="100">
            <HoverCardTrigger as-child>
              <button
                type="button"
                class="flex items-center gap-1 rounded-sm bg-muted px-2 py-0.5 outline-none focus-visible:ring-2 focus-visible:ring-brand"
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
          <span
            v-for="role in LEGEND_ROLES"
            :key="role"
            class="flex items-center gap-1 text-muted-foreground"
          >
            <span
              class="size-2 rounded-xs"
              :style="{ background: ROLE_COLOR[role] }"
            />
            {{ t(`roles.${role}`) }}
          </span>
        </div>
        <span class="text-muted-foreground">{{ t("sankey.explain") }}</span>
      </div>
      <FlowSankey
        :scenario="scenario"
        :view="view"
        :highlight="highlight"
      />
    </section>

    <FlowExplore
      :key="scenarioId"
      v-model:highlight="highlight"
      :scenario="scenario"
    />

    <ReplayStrip
      v-model="replayHour"
      :scenario="scenario"
    />
  </div>
</template>
