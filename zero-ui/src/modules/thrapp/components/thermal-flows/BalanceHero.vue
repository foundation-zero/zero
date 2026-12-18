<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { computed } from "vue";
import HeroGauge from "./HeroGauge.vue";
import InfoHint from "./InfoHint.vue";
import { ROLE_COLOR } from "./thermal-flows.consts";
import { FlowNodeId, FlowRole, FlowSummary, Scenario } from "./thermal-flows.types";
import { bufferNet, sourceRows } from "./thermal-flows.utils";

const props = defineProps<{ scenario: Scenario; summary: FlowSummary; idle: FlowNodeId[] }>();

const t = tScoped("thrapp.views.thermalFlows");

const VISIBLE_SOURCES = 3;

const kW = (value: number) => value.toFixed(1);
const percent = (share: number) => t("percent", { value: (share * 100).toFixed(1) });
const signed = (value: number) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${kW(Math.abs(value))}`;

const rows = computed(() => sourceRows(props.scenario));
const sources = computed(() => {
  const named = rows.value
    .slice(0, VISIBLE_SOURCES)
    .map((row) => ({ ...row, key: row.id as string, name: t(`nodes.${row.id}`) }));
  const rest = rows.value.slice(VISIBLE_SOURCES);
  if (!rest.length) {
    return named;
  }
  const restKW = rest.reduce((sum, row) => sum + row.kW, 0);
  const restKWe = rest.reduce((sum, row) => sum + (row.kWe ?? 0), 0);
  return [
    ...named,
    {
      key: "rest",
      role: rest[0].role,
      kW: restKW,
      kWe: restKWe || undefined,
      cop: restKWe ? restKW / restKWe : undefined,
      name: t("generation.others", { count: String(rest.length) }),
    },
  ];
});
const maxSource = computed(() => Math.max(...rows.value.map((r) => r.kW), 1));

const consumption = computed(() => {
  const into = (id: FlowNodeId) =>
    props.scenario.flows.filter((f) => f.target === id).reduce((sum, f) => sum + f.kW, 0);
  const items: { id: FlowNodeId; role: FlowRole }[] = [
    { id: "hotWater", role: "use" },
    { id: "cooling", role: "use" },
    { id: "freshWater", role: "use" },
    { id: "loss", role: "loss" },
    { id: "unmeasured", role: "unmeasured" },
  ];
  return items.map((item) => ({ ...item, kW: into(item.id) }));
});
const maxConsumption = computed(() => Math.max(...consumption.value.map((c) => c.kW), 1));

const nets = computed(() => bufferNet(props.scenario.flows));
const netBuffer = computed(() => nets.value.pcm + nets.value.dhw);
const buffers = computed(() =>
  (["pcm", "dhw"] as const).map((id) => {
    const { storedKWh, capacityKWh, waterLevel } = props.scenario.buffers[id];
    const fill = storedKWh / capacityKWh;
    return { id, storedKWh, capacityKWh, fill, waterLevel, net: nets.value[id] };
  }),
);
const bufferTotals = computed(() => ({
  stored: buffers.value.reduce((sum, b) => sum + b.storedKWh, 0),
  capacity: buffers.value.reduce((sum, b) => sum + b.capacityKWh, 0),
}));

// Share splits the footprint; Recovered splits the waste heat on offer into kept and lost.
const footprint = computed(() => [
  { role: "capture" as const, kW: props.summary.capture },
  { role: "generation" as const, kW: props.summary.generation },
  { role: "loss" as const, kW: props.summary.loss },
]);
const recovery = computed(() => {
  const { capture, lostViaAssets, wasteHeatLost } = props.summary;
  return [
    { role: "capture" as const, kW: capture + lostViaAssets - wasteHeatLost },
    { role: "loss" as const, kW: wasteHeatLost },
  ];
});

const CARD = "flex min-w-0 flex-col rounded-xl border border-border-subtle bg-card p-6";
const TITLE = "flex items-center gap-1.5 font-headers text-xl";
const METRIC = "mt-3 font-headers text-4xl font-bold tabular-nums";
const UNIT = "ml-1.5 text-xl font-semibold text-muted-foreground";
</script>

<template>
  <section class="grid gap-4 md:grid-cols-2 xl:grid-cols-5">
    <article :class="CARD">
      <h2 :class="TITLE">
        {{ t("cop.title") }}
        <InfoHint
          :label="t('cop.title')"
          :text="t('cop.info')"
        />
      </h2>
      <div :class="[METRIC, 'text-brand']">{{ summary.systemCop.toFixed(1) }}</div>
      <p class="mt-1 text-sm tabular-nums">
        {{
          t("cop.formula", {
            heat: kW(summary.heatIn),
            electricity: summary.electricity.toFixed(2),
          })
        }}
      </p>
      <div class="mt-auto border-t border-border-subtle pt-4 tabular-nums">
        <div class="flex items-baseline gap-2 text-xs">
          {{ t("cop.delivered") }}
          <span class="font-headers text-xl font-bold">{{ summary.deliveredCop.toFixed(1) }}</span>
        </div>
        <p class="mt-1 text-xs text-muted-foreground">
          {{
            t("cop.deliveredFormula", {
              use: kW(summary.use),
              electricity: summary.electricity.toFixed(2),
            })
          }}
        </p>
      </div>
    </article>

    <article :class="CARD">
      <h2 :class="TITLE">
        {{ t("wasteHeat.title") }}
        <InfoHint
          :label="t('wasteHeat.title')"
          :text="t('wasteHeat.info')"
        />
      </h2>
      <div :class="METRIC">
        {{ kW(summary.capture) }}<span :class="UNIT">{{ t("unit.kW") }}</span>
      </div>
      <div class="mt-auto grid grid-cols-2 gap-4 pt-4">
        <HeroGauge
          :parts="footprint"
          :value="percent(summary.wasteHeatUsage)"
          :label="t('wasteHeat.share')"
        />
        <HeroGauge
          :parts="recovery"
          :value="percent(summary.wasteHeatCapture)"
          :label="t('wasteHeat.recovered')"
          :note="t('wasteHeat.toSea', { value: kW(summary.wasteHeatLost) })"
        />
      </div>
    </article>

    <article :class="CARD">
      <h2 :class="TITLE">{{ t("generation.title") }}</h2>
      <div :class="METRIC">
        {{ kW(summary.heatIn) }}<span :class="UNIT">{{ t("unit.kW") }}</span>
      </div>
      <table class="mt-4 w-full text-xs tabular-nums">
        <thead class="text-[11px] text-muted-foreground">
          <tr>
            <th class="pb-1" />
            <th class="pb-1 pl-2 text-right font-normal">{{ t("generation.heat") }}</th>
            <th class="pb-1 pl-2 text-right font-normal">{{ t("generation.electricity") }}</th>
            <th class="pb-1 pl-2 text-right font-normal">{{ t("generation.cop") }}</th>
          </tr>
        </thead>
        <tbody>
          <template
            v-for="row in sources"
            :key="row.key"
          >
            <tr>
              <td class="w-full max-w-0 pt-1.5">
                <span class="flex items-center gap-2">
                  <span
                    class="size-2 shrink-0 rounded-xs"
                    :style="{ background: ROLE_COLOR[row.role] }"
                  />
                  <span class="truncate">{{ row.name }}</span>
                </span>
              </td>
              <td class="pt-1.5 pl-2 text-right whitespace-nowrap">
                {{ t("kW", { value: kW(row.kW) }) }}
              </td>
              <td class="pt-1.5 pl-2 text-right whitespace-nowrap text-muted-foreground">
                {{ row.kWe ? t("kWe", { value: row.kWe.toFixed(2) }) : "—" }}
              </td>
              <td class="pt-1.5 pl-2 text-right text-brand">
                {{ row.cop ? row.cop.toFixed(1) : "—" }}
              </td>
            </tr>
            <tr aria-hidden="true">
              <td
                colspan="4"
                class="pt-1"
              >
                <div class="h-0.5 rounded-full bg-muted">
                  <div
                    class="h-full rounded-full"
                    :style="{
                      width: `${(row.kW / maxSource) * 100}%`,
                      background: ROLE_COLOR[row.role],
                    }"
                  />
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
      <p
        v-if="idle.length"
        class="mt-auto pt-4 text-xs text-muted-foreground"
        :title="idle.map((id) => t(`nodes.${id}`)).join(', ')"
      >
        {{ t("generation.idle", { count: String(idle.length) }) }}
      </p>
    </article>

    <article :class="CARD">
      <h2 :class="TITLE">
        {{ t("buffer.title") }}
        <InfoHint
          :label="t('buffer.title')"
          :text="t('buffer.info')"
        />
      </h2>
      <div :class="[METRIC, 'text-thermalflows-buffer-foreground']">
        {{ signed(netBuffer) }}<span :class="UNIT">{{ t("unit.kW") }}</span>
      </div>
      <p class="mt-1 text-xs text-muted-foreground tabular-nums">
        {{
          t("kWh", { value: String(bufferTotals.stored), capacity: String(bufferTotals.capacity) })
        }}
      </p>
      <div class="mt-4 grid grid-cols-2 gap-3">
        <div
          v-for="buffer in buffers"
          :key="buffer.id"
          class="flex min-w-0 gap-2.5"
        >
          <div class="flex shrink-0 gap-1">
            <div
              v-if="buffer.waterLevel !== undefined"
              class="relative h-24 w-3.5 overflow-hidden rounded-md bg-muted"
              role="meter"
              :aria-valuenow="Math.round(buffer.waterLevel * 100)"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-label="`${t(`buffer.${buffer.id}`)} · ${t('buffer.waterLevel')}`"
            >
              <div
                class="absolute inset-x-0 bottom-0 rounded-md bg-flows-fill-high transition-[height] duration-500"
                :style="{ height: `${buffer.waterLevel * 100}%` }"
              />
            </div>
            <div
              class="relative h-24 overflow-hidden rounded-md bg-muted"
              :class="buffer.waterLevel === undefined ? 'w-6' : 'w-3.5'"
              role="meter"
              :aria-valuenow="Math.round(buffer.fill * 100)"
              aria-valuemin="0"
              aria-valuemax="100"
              :aria-label="`${t(`buffer.${buffer.id}`)} · ${t('buffer.heat')}`"
            >
              <div
                class="absolute inset-x-0 bottom-0 rounded-md bg-thermalflows-buffer transition-[height] duration-500"
                :style="{ height: `${buffer.fill * 100}%` }"
              />
            </div>
          </div>
          <div class="flex min-w-0 flex-col text-xs">
            <span class="truncate text-sm">{{ t(`buffer.${buffer.id}`) }}</span>
            <span class="mt-auto font-headers text-2xl font-bold whitespace-nowrap tabular-nums">
              {{
                t("ratio", {
                  value: String(buffer.storedKWh),
                  capacity: String(buffer.capacityKWh),
                })
              }}
            </span>
            <span class="text-[11px] text-muted-foreground">{{ t("unit.kWh") }}</span>
            <span
              v-if="Math.abs(buffer.net) >= 0.05"
              class="text-[11px] text-muted-foreground tabular-nums"
            >
              {{ t("kW", { value: signed(buffer.net) }) }}
            </span>
          </div>
        </div>
      </div>
      <div class="mt-auto flex gap-3 pt-3 text-[11px] text-muted-foreground">
        <span class="flex items-center gap-1">
          <span class="size-2 rounded-xs bg-thermalflows-buffer" />
          {{ t("buffer.heat") }}
        </span>
        <span class="flex items-center gap-1">
          <span class="size-2 rounded-xs bg-flows-fill-high" />
          {{ t("buffer.waterLevel") }}
        </span>
      </div>
    </article>

    <!-- Two columns leave the fifth card alone, so it takes the whole row. -->
    <article :class="[CARD, 'md:max-xl:col-span-2']">
      <h2 :class="TITLE">{{ t("consumption.title") }}</h2>
      <div :class="METRIC">
        {{ kW(summary.heatOut) }}<span :class="UNIT">{{ t("unit.kW") }}</span>
      </div>
      <ul class="mt-4 flex flex-col gap-2.5 text-xs tabular-nums">
        <li
          v-for="item in consumption"
          :key="item.id"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="flex min-w-0 items-center gap-2">
              <span
                class="size-2 shrink-0 rounded-xs"
                :style="{ background: ROLE_COLOR[item.role] }"
              />
              <span class="truncate">{{ t(`nodes.${item.id}`) }}</span>
            </span>
            {{ t("kW", { value: kW(item.kW) }) }}
          </div>
          <div
            class="mt-1 h-0.5 rounded-full bg-muted"
            aria-hidden="true"
          >
            <div
              class="h-full rounded-full"
              :style="{
                width: `${(item.kW / maxConsumption) * 100}%`,
                background: ROLE_COLOR[item.role],
              }"
            />
          </div>
        </li>
      </ul>
    </article>
  </section>
</template>
