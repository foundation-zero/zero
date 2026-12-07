<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { tScoped } from "@/modules/common/lib/utils";
import { useElementSize } from "@vueuse/core";
import { sumBy } from "lodash";
import { computed, ref, useTemplateRef } from "vue";
import ChartTooltip from "./ChartTooltip.vue";
import JoinedToggle from "./JoinedToggle.vue";
import {
  EXPLORE_FLOWS,
  EXPLORE_FORMS,
  ROLE_COLOR,
  SUNBURST_SIZE,
  TREEMAP_SIZE,
} from "./thermal-flows.consts";
import { Arc, ChartTip, ExploreFlow, FlowNodeId, Scenario, Segment } from "./thermal-flows.types";
import { heatInSegments, heatOutSegments, ringArcs, sliceTreemap } from "./thermal-flows.utils";

const props = defineProps<{ scenario: Scenario }>();

const highlight = defineModel<FlowNodeId[]>("highlight", { required: true });

const t = tScoped("thrapp.views.thermalFlows");

const flow = ref<ExploreFlow>("both");
const form = ref<(typeof EXPLORE_FORMS)[number]>("both");
const selected = ref<string>();
const tip = ref<ChartTip>();

const RADII: [number, number][] = [
  [72, 108],
  [112, 160],
];
const TILE_GAP = 3;
const MIN_LABELLED_TILE = { width: 70, height: 34 };

// Treemaps are laid out at their rendered width, so their text keeps its size.
const treemapBox = useTemplateRef("treemapBox");
const { width: treemapWidth } = useElementSize(treemapBox);

const CHAR_WIDTH = 6.5;
const fit = (text: string, width: number) => {
  const room = Math.floor((width - 20) / CHAR_WIDTH);
  return text.length <= room ? text : `${text.slice(0, Math.max(1, room - 1))}…`;
};

const heatIn = computed(() => heatInSegments(props.scenario));
const heatOut = computed(() => heatOutSegments(props.scenario));
const totalIn = computed(() => sumBy(heatIn.value[0], "kW"));
const totalOut = computed(() => sumBy(heatOut.value[0], "kW"));

const arcs = computed(() => {
  const sideOf = (side: "in" | "out") => (arc: Arc) => ({ ...arc, side });
  if (flow.value === "in") {
    return ringArcs(heatIn.value, -Math.PI / 2, 2 * Math.PI, RADII).map(sideOf("in"));
  }
  if (flow.value === "out") {
    return ringArcs(heatOut.value, -Math.PI / 2, 2 * Math.PI, RADII).map(sideOf("out"));
  }
  return [
    ...ringArcs(heatIn.value, Math.PI, Math.PI, RADII).map(sideOf("in")),
    ...ringArcs(heatOut.value, 0, Math.PI, RADII).map(sideOf("out")),
  ].map((arc, i) => ({ ...arc, key: `${i}-${arc.key}` }));
});

// In & out puts the two treemaps side by side, each as wide as its share, so area is comparable.
const treemaps = computed(() => {
  const sides = [
    { side: "in" as const, rings: heatIn.value, total: totalIn.value },
    { side: "out" as const, rings: heatOut.value, total: totalOut.value },
  ].filter(({ side }) => flow.value === "both" || flow.value === side);
  const sum = sumBy(sides, "total") || 1;
  const width = (Math.round(treemapWidth.value) || TREEMAP_SIZE.width) - (sides.length - 1) * 24;
  return sides.map(({ side, rings, total }) => {
    const ownWidth = sides.length > 1 ? (width * total) / sum : width;
    return {
      side,
      width: ownWidth,
      tiles: sliceTreemap(rings[0], rings[1], ownWidth, TREEMAP_SIZE.height),
    };
  });
});

const legend = computed(() =>
  [
    { side: "in" as const, rings: heatIn.value },
    { side: "out" as const, rings: heatOut.value },
  ]
    .filter(({ side }) => flow.value === "both" || flow.value === side)
    .map(({ side, rings }) => ({
      side,
      groups: rings[0].map((group) => ({
        group,
        parts: rings[1].filter(
          (part) => part.role === group.role && (side === "out" || part.key !== group.key),
        ),
      })),
    })),
);

const labelOf = ({ label }: Segment) =>
  t(
    label.key,
    label.params?.asset ? { asset: t(`nodes.${label.params.asset}`) } : (label.params ?? {}),
  );

const kW = (value: number) => t("kW", { value: value.toFixed(1) });

const showTip = (segment: Segment, side: "in" | "out", event: MouseEvent) => {
  const total = side === "in" ? totalIn.value : totalOut.value;
  tip.value = {
    key: `${side}-${segment.key}`,
    title: labelOf(segment),
    detail: t("explore.tip", {
      value: kW(segment.kW),
      share: Math.round((segment.kW / (total || 1)) * 100).toString(),
      side: t(side === "in" ? "explore.heatIn" : "explore.heatOut").toLowerCase(),
    }),
    x: event.clientX,
    y: event.clientY,
  };
};

// The groups of each side shown, for the legend above the treemap.
const treemapGroups = computed(() =>
  treemaps.value.flatMap(({ side }) =>
    (side === "in" ? heatIn : heatOut).value[0].map((group) => ({ side, group })),
  ),
);

const select = (segment: Segment & { key: string }) => {
  const same = selected.value === segment.key;
  selected.value = same ? undefined : segment.key;
  highlight.value = same ? [] : segment.nodes;
};

const clear = () => {
  selected.value = undefined;
  highlight.value = [];
};

const dim = ({ nodes }: Segment) =>
  highlight.value.length > 0 && !nodes.some((id) => highlight.value.includes(id));
</script>

<template>
  <section class="rounded-xl border border-border-subtle bg-card p-6">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="font-headers text-xl">{{ t("explore.title") }}</h2>
      <div class="flex flex-wrap gap-2">
        <JoinedToggle
          v-model="flow"
          :label="t('explore.flows.both')"
          :options="EXPLORE_FLOWS.map((value) => ({ value, label: t(`explore.flows.${value}`) }))"
        />
        <JoinedToggle
          v-model="form"
          :label="t('explore.forms.both')"
          :options="EXPLORE_FORMS.map((value) => ({ value, label: t(`explore.forms.${value}`) }))"
        />
      </div>
    </header>

    <div class="mt-5 flex flex-wrap items-start gap-8">
      <div
        v-if="form !== 'treemap'"
        class="flex flex-wrap gap-6"
      >
        <svg
          :viewBox="`${-SUNBURST_SIZE / 2} ${-SUNBURST_SIZE / 2} ${SUNBURST_SIZE} ${SUNBURST_SIZE}`"
          class="w-72 shrink-0"
          role="group"
          :aria-label="t('explore.label')"
        >
          <path
            v-for="arc in arcs"
            :key="arc.key"
            :d="arc.path"
            :fill="ROLE_COLOR[arc.role]"
            :fill-opacity="dim(arc) ? 0.2 : arc.ring ? 0.7 : 0.95"
            :stroke="arc.role === 'unmeasured' ? 'var(--thermalflows-unmeasured-hatch)' : undefined"
            :stroke-dasharray="arc.role === 'unmeasured' ? '3 2' : undefined"
            class="cursor-pointer transition-[fill-opacity] outline-none focus-visible:stroke-brand focus-visible:stroke-2"
            tabindex="0"
            role="button"
            :aria-pressed="selected === arc.key"
            @click="select(arc)"
            @keydown.enter.space.prevent="select(arc)"
            @mouseenter="(event) => showTip(arc, arc.side, event)"
            @mouseleave="tip = undefined"
          />
          <line
            v-if="flow === 'both'"
            :x1="-RADII[1][1] - 6"
            :x2="RADII[1][1] + 6"
            y1="0"
            y2="0"
            class="stroke-card"
            stroke-width="3"
          />
          <g
            class="pointer-events-none"
            text-anchor="middle"
          >
            <template v-if="flow !== 'out'">
              <text
                :y="flow === 'both' ? -34 : -10"
                class="fill-muted-foreground text-[10px] uppercase"
              >
                {{ t("explore.heatIn") }}
              </text>
              <text
                :y="flow === 'both' ? -10 : 16"
                class="fill-foreground font-headers text-2xl"
              >
                {{ totalIn.toFixed(1) }}
              </text>
            </template>
            <template v-if="flow !== 'in'">
              <text
                :y="flow === 'both' ? 22 : 16"
                class="fill-foreground font-headers"
                :class="flow === 'both' ? 'text-sm' : 'text-2xl'"
              >
                {{ flow === "both" ? kW(totalOut) : totalOut.toFixed(1) }}
              </text>
              <text
                :y="flow === 'both' ? 38 : -10"
                class="fill-muted-foreground text-[10px] uppercase"
              >
                {{ t("explore.heatOut") }}
              </text>
            </template>
          </g>
        </svg>

        <div class="flex w-56 flex-col gap-3 text-xs tabular-nums">
          <div
            v-for="{ side, groups } in legend"
            :key="side"
          >
            <div class="mb-1 text-[10px] text-muted-foreground uppercase">
              {{ t(side === "in" ? "explore.heatIn" : "explore.heatOut") }}
            </div>
            <template
              v-for="{ group, parts } in groups"
              :key="group.key"
            >
              <div class="flex items-center justify-between gap-2 font-medium">
                <span class="flex items-center gap-2">
                  <span
                    class="size-2 rounded-xs"
                    :style="{ background: ROLE_COLOR[group.role] }"
                  />
                  {{ labelOf(group) }}
                </span>
                {{ kW(group.kW) }}
              </div>
              <div
                v-for="part in parts"
                :key="part.key"
                class="flex justify-between gap-2 pl-4 text-muted-foreground"
              >
                <span>{{ labelOf(part) }}</span>
                {{ kW(part.kW) }}
              </div>
            </template>
          </div>
          <Button
            v-if="selected"
            variant="outline"
            size="sm"
            class="self-start"
            @click="clear"
          >
            {{ t("explore.clear") }}
          </Button>
        </div>
      </div>

      <div
        v-if="form !== 'sunburst'"
        ref="treemapBox"
        class="min-w-0 flex-1"
      >
        <div class="mb-2 flex flex-wrap justify-end gap-x-3 gap-y-1 text-xs text-muted-foreground">
          <span
            v-for="{ side, group } in treemapGroups"
            :key="`${side}-${group.key}`"
            class="flex items-center gap-1 tabular-nums"
          >
            <span
              class="size-2 rounded-xs"
              :style="{ background: ROLE_COLOR[group.role] }"
            />
            {{ labelOf(group) }} · {{ kW(group.kW) }}
          </span>
        </div>
        <div class="flex items-center gap-2">
          <template
            v-for="(map, i) in treemaps"
            :key="map.side"
          >
            <span
              v-if="i"
              class="text-xl text-muted-foreground"
            >
              =
            </span>
            <svg
              :viewBox="`0 0 ${map.width} ${TREEMAP_SIZE.height}`"
              :width="map.width"
              :height="TREEMAP_SIZE.height"
              class="shrink-0"
              role="group"
              :aria-label="t(map.side === 'in' ? 'explore.heatIn' : 'explore.heatOut')"
            >
              <g
                v-for="tile in map.tiles"
                :key="tile.key"
                class="cursor-pointer"
                tabindex="0"
                role="button"
                :aria-pressed="selected === `${map.side}-${tile.key}`"
                @click="select({ ...tile, key: `${map.side}-${tile.key}` })"
                @keydown.enter.space.prevent="select({ ...tile, key: `${map.side}-${tile.key}` })"
                @mouseenter="(event) => showTip(tile, map.side, event)"
                @mouseleave="tip = undefined"
              >
                <rect
                  :x="tile.x + TILE_GAP / 2"
                  :y="tile.y + TILE_GAP / 2"
                  :width="Math.max(1, tile.width - TILE_GAP)"
                  :height="Math.max(1, tile.height - TILE_GAP)"
                  rx="6"
                  :fill="ROLE_COLOR[tile.role]"
                  :fill-opacity="dim(tile) ? 0.2 : 0.85"
                  class="transition-[fill-opacity]"
                />
                <template
                  v-if="
                    tile.width >= MIN_LABELLED_TILE.width && tile.height >= MIN_LABELLED_TILE.height
                  "
                >
                  <text
                    :x="tile.x + 10"
                    :y="tile.y + 20"
                    class="pointer-events-none text-xs"
                    :class="tile.role === 'capture' ? 'fill-black' : 'fill-white'"
                  >
                    {{ fit(labelOf(tile), tile.width) }}
                  </text>
                  <text
                    :x="tile.x + 10"
                    :y="tile.y + 34"
                    class="pointer-events-none text-[11px]"
                    :class="tile.role === 'capture' ? 'fill-black/70' : 'fill-white/80'"
                  >
                    {{ kW(tile.kW) }}
                  </text>
                </template>
              </g>
            </svg>
          </template>
        </div>
      </div>
    </div>

    <ChartTooltip :tip="tip" />
  </section>
</template>
