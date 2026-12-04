<script setup lang="ts">
import { HoverCard, HoverCardContent, HoverCardTrigger } from "@/components/ui/hover-card";
import { tScoped } from "@/modules/common/lib/utils";
import { RiArrowRightLine, RiInformationLine } from "@remixicon/vue";
import { computed } from "vue";
import { ROLE_COLOR } from "./thermal-flows.consts";
import { FlowNodeId, FlowRole, FlowSummary, Scenario } from "./thermal-flows.types";
import { arcPath, bufferNet, sourceRows } from "./thermal-flows.utils";

const props = defineProps<{ scenario: Scenario; summary: FlowSummary; idle: FlowNodeId[] }>();

const t = tScoped("thrapp.views.thermalFlows");

const VISIBLE_SOURCES = 3;

const kW = (value: number) => value.toFixed(1);

const rows = computed(() => sourceRows(props.scenario));
const sources = computed(() => {
  const shown = rows.value.slice(0, VISIBLE_SOURCES);
  const rest = rows.value.slice(VISIBLE_SOURCES);
  const restKWe = rest.reduce((sum, row) => sum + (row.kWe ?? 0), 0);
  const restKW = rest.reduce((sum, row) => sum + row.kW, 0);
  return rest.length
    ? [
        ...shown,
        {
          id: undefined,
          role: rest[0].role,
          kW: restKW,
          kWe: restKWe || undefined,
          cop: restKWe ? restKW / restKWe : undefined,
          count: rest.length,
        },
      ]
    : shown;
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
    const { storedKWh, capacityKWh } = props.scenario.buffers[id];
    return { id, storedKWh, capacityKWh, fill: storedKWh / capacityKWh, net: nets.value[id] };
  }),
);
const bufferTotals = computed(() => ({
  stored: buffers.value.reduce((sum, b) => sum + b.storedKWh, 0),
  capacity: buffers.value.reduce((sum, b) => sum + b.capacityKWh, 0),
}));
const bufferState = computed(() =>
  Math.abs(netBuffer.value) < 0.05 ? "steady" : netBuffer.value > 0 ? "charging" : "discharging",
);

// The gauge splits the footprint into capture, generation and loss along a half circle.
const gauge = computed(() => {
  const parts = [
    { role: "capture" as const, kW: props.summary.capture },
    { role: "generation" as const, kW: props.summary.generation },
    { role: "loss" as const, kW: props.summary.loss },
  ];
  const total = parts.reduce((sum, p) => sum + p.kW, 0) || 1;
  let angle = Math.PI;
  return parts
    .filter((p) => p.kW > 0)
    .map((p) => {
      const start = angle;
      angle += (Math.PI * p.kW) / total;
      return { ...p, path: arcPath(48, 62, start + 0.015, Math.max(start + 0.03, angle - 0.015)) };
    });
});

const signed = (value: number) => `${value > 0 ? "+" : value < 0 ? "−" : ""}${kW(Math.abs(value))}`;
</script>

<template>
  <section class="grid gap-4 xl:grid-cols-[minmax(16rem,0.8fr)_1fr_auto_1fr_auto_1fr]">
    <div class="flex flex-col gap-4">
      <div class="rounded-xl border border-border-subtle bg-card p-5">
        <div class="flex items-center gap-1 text-xs text-muted-foreground uppercase">
          {{ t("cop.title") }}
          <HoverCard :open-delay="100">
            <HoverCardTrigger as-child>
              <button
                type="button"
                class="rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-brand"
                :aria-label="t('cop.info')"
              >
                <RiInformationLine class="size-4" />
              </button>
            </HoverCardTrigger>
            <HoverCardContent class="w-96 text-sm leading-relaxed">
              {{ t("cop.info") }}
            </HoverCardContent>
          </HoverCard>
        </div>
        <div class="mt-2 flex items-center gap-3">
          <span class="font-headers text-5xl text-brand tabular-nums">
            {{ summary.systemCop.toFixed(1) }}
          </span>
          <span class="text-xs leading-tight text-muted-foreground">
            {{
              t("cop.formula", {
                heat: kW(summary.heatIn),
                electricity: summary.electricity.toFixed(2),
              })
            }}
            <br />
            {{ t("cop.assets", { count: String(rows.length) }) }}
          </span>
        </div>
        <p class="mt-3 text-xs">
          {{ t("cop.delivered", { value: summary.deliveredCop.toFixed(1) }) }}
          <span class="text-muted-foreground">
            ·
            {{
              t("cop.deliveredFormula", {
                use: kW(summary.use),
                electricity: summary.electricity.toFixed(2),
              })
            }}
          </span>
        </p>
      </div>

      <div class="rounded-xl border border-border-subtle bg-card p-5">
        <div class="text-xs text-muted-foreground uppercase">{{ t("footprint.title") }}</div>
        <div class="mt-3 flex items-center gap-4">
          <svg
            viewBox="-70 -70 140 74"
            class="w-32 shrink-0"
            aria-hidden="true"
          >
            <path
              :d="arcPath(48, 62, Math.PI, 2 * Math.PI)"
              class="fill-muted"
            />
            <path
              v-for="part in gauge"
              :key="part.role"
              :d="part.path"
              :fill="ROLE_COLOR[part.role]"
            />
          </svg>
          <div>
            <div class="font-headers text-3xl tabular-nums">
              {{ t("percent", { value: (summary.wasteHeatUsage * 100).toFixed(1) }) }}
            </div>
            <div class="text-xs text-muted-foreground">{{ t("footprint.label") }}</div>
          </div>
        </div>
        <div class="mt-3 flex flex-wrap gap-x-3 text-xs text-muted-foreground">
          <span class="flex items-center gap-1">
            <span class="size-2 rounded-xs bg-thermalflows-capture" />
            {{ t("footprint.capture", { value: kW(summary.capture) }) }}
          </span>
          <span class="flex items-center gap-1">
            <span class="size-2 rounded-xs bg-thermalflows-generation" />
            {{ t("footprint.generation", { value: kW(summary.generation) }) }}
          </span>
          <span class="flex items-center gap-1">
            <span class="size-2 rounded-xs bg-thermalflows-loss" />
            {{ t("footprint.loss", { value: kW(summary.loss) }) }}
          </span>
        </div>
      </div>
    </div>

    <div class="rounded-xl border border-border-subtle bg-card p-5">
      <div class="text-xs text-muted-foreground uppercase">{{ t("generation.title") }}</div>
      <div class="mt-2 flex items-baseline gap-3">
        <span class="font-headers text-4xl tabular-nums">{{
          t("kW", { value: kW(summary.heatIn) })
        }}</span>
        <span class="text-xs text-muted-foreground">{{ t("generation.into") }}</span>
      </div>
      <p class="mt-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
        <span class="rounded-sm bg-constructive px-2 py-0.5 text-inverse-foreground">
          {{ t("generation.capture", { value: (summary.wasteHeatCapture * 100).toFixed(1) }) }}
        </span>
        {{ t("generation.toSea", { value: kW(summary.loss) }) }}
      </p>
      <table class="mt-4 w-full text-xs tabular-nums">
        <thead class="text-muted-foreground">
          <tr>
            <th class="pb-2 text-left font-normal">{{ t("generation.asset") }}</th>
            <th class="pb-2" />
            <th class="pb-2 text-right font-normal">{{ t("generation.heat") }}</th>
            <th class="pb-2 text-right font-normal">{{ t("generation.electricity") }}</th>
            <th class="pb-2 text-right font-normal">{{ t("generation.cop") }}</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in sources"
            :key="row.id ?? 'rest'"
          >
            <td class="py-1 pr-2">
              <span class="flex items-center gap-2">
                <span
                  class="size-2 shrink-0 rounded-xs"
                  :style="{ background: ROLE_COLOR[row.role] }"
                />
                {{
                  row.id
                    ? t(`nodes.${row.id}`)
                    : t("generation.others", { count: String((row as { count: number }).count) })
                }}
              </span>
            </td>
            <td class="w-24 py-1">
              <div class="h-1.5 rounded-full bg-muted">
                <div
                  class="h-full rounded-full"
                  :style="{
                    width: `${Math.min(100, (row.kW / maxSource) * 100)}%`,
                    background: ROLE_COLOR[row.role],
                  }"
                />
              </div>
            </td>
            <td class="py-1 text-right">{{ t("kW", { value: kW(row.kW) }) }}</td>
            <td class="py-1 text-right text-muted-foreground">
              {{ row.kWe ? t("kWe", { value: row.kWe.toFixed(2) }) : "—" }}
            </td>
            <td class="py-1 text-right text-brand">{{ row.cop ? row.cop.toFixed(1) : "—" }}</td>
          </tr>
        </tbody>
      </table>
      <p
        v-if="idle.length"
        class="mt-2 text-xs text-muted-foreground"
      >
        {{ t("generation.idle", { assets: idle.map((id) => t(`nodes.${id}`)).join(", ") }) }}
      </p>
    </div>

    <RiArrowRightLine class="hidden size-5 self-center text-muted-foreground xl:block" />

    <div class="rounded-xl border border-border-subtle bg-card p-5">
      <div class="text-xs text-muted-foreground uppercase">{{ t("buffer.title") }}</div>
      <div class="mt-2 flex items-baseline gap-3">
        <span class="font-headers text-4xl text-thermalflows-buffer-foreground tabular-nums">
          {{ t("kW", { value: signed(netBuffer) }) }}
        </span>
        <span class="text-xs text-muted-foreground">
          {{
            t(`buffer.${bufferState}`, {
              stored: String(bufferTotals.stored),
              capacity: String(bufferTotals.capacity),
            })
          }}
        </span>
      </div>
      <div class="mt-4 grid grid-cols-2 gap-4">
        <div
          v-for="buffer in buffers"
          :key="buffer.id"
          class="flex items-end gap-3"
        >
          <div
            class="relative h-28 w-12 shrink-0 overflow-hidden rounded-lg border border-border"
            role="meter"
            :aria-valuenow="Math.round(buffer.fill * 100)"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-label="t(`buffer.${buffer.id}`)"
          >
            <div
              class="absolute inset-x-0.5 bottom-0.5 rounded-md bg-thermalflows-buffer transition-[height] duration-500"
              :style="{ height: `calc(${buffer.fill * 100}% - 4px)` }"
            />
          </div>
          <div class="min-w-0 text-xs">
            <div class="text-sm">{{ t(`buffer.${buffer.id}`) }}</div>
            <div class="text-muted-foreground">{{ t(`buffer.${buffer.id}Parts`) }}</div>
            <div class="mt-1 font-headers text-xl whitespace-nowrap tabular-nums">
              {{
                t("kWh", {
                  value: String(buffer.storedKWh),
                  capacity: String(buffer.capacityKWh),
                })
              }}
            </div>
            <div class="text-muted-foreground">
              {{ t("buffer.fill", { value: Math.round(buffer.fill * 100).toString() }) }}
              <template v-if="Math.abs(buffer.net) >= 0.05">
                · {{ t("kW", { value: signed(buffer.net) }) }}
              </template>
            </div>
          </div>
        </div>
      </div>
      <p class="mt-3 text-xs text-muted-foreground">{{ t("buffer.estimated") }}</p>
    </div>

    <RiArrowRightLine class="hidden size-5 self-center text-muted-foreground xl:block" />

    <div class="rounded-xl border border-border-subtle bg-card p-5">
      <div class="text-xs text-muted-foreground uppercase">{{ t("consumption.title") }}</div>
      <div class="mt-2 flex items-baseline gap-3">
        <span class="font-headers text-4xl tabular-nums">{{
          t("kW", { value: kW(summary.heatOut) })
        }}</span>
        <span class="text-xs text-muted-foreground">{{ t("consumption.out") }}</span>
      </div>
      <ul class="mt-4 flex flex-col gap-2 text-xs tabular-nums">
        <li
          v-for="item in consumption"
          :key="item.id"
          class="grid grid-cols-[1fr_6rem_4rem] items-center gap-2"
        >
          <span class="flex items-center gap-2">
            <span
              class="size-2 shrink-0 rounded-xs"
              :style="{ background: ROLE_COLOR[item.role] }"
            />
            {{ t(`nodes.${item.id}`) }}
          </span>
          <span class="h-1.5 rounded-full bg-muted">
            <span
              class="block h-full rounded-full"
              :style="{
                width: `${(item.kW / maxConsumption) * 100}%`,
                background: ROLE_COLOR[item.role],
              }"
            />
          </span>
          <span class="text-right">{{ t("kW", { value: kW(item.kW) }) }}</span>
        </li>
      </ul>
    </div>
  </section>
</template>
