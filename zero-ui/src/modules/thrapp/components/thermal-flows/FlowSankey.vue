<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { onKeyStroke, useElementSize } from "@vueuse/core";
import { computed, ref, useId, useTemplateRef, watch } from "vue";
import { useRouter } from "vue-router";
import ChartTooltip from "./ChartTooltip.vue";
import NodeDetails from "./NodeDetails.vue";
import { NODE_BY_ID, ROLE_COLOR, SANKEY_SIZE } from "./thermal-flows.consts";
import {
  ChartTip,
  FlowNodeId,
  FlowRole,
  SankeyLink,
  SankeyNode,
  Scenario,
} from "./thermal-flows.types";
import { layoutSankey, spreadLabels } from "./thermal-flows.utils";

const props = defineProps<{
  scenario: Scenario;
  view: "asset" | "module";
  /** Nodes picked in the explore section; their bands stay bright. */
  highlight: FlowNodeId[];
}>();

const t = tScoped("thrapp.views.thermalFlows");
const router = useRouter();
const uid = useId();

const { height, nodeWidth } = SANKEY_SIZE;
const TOP = 36;

// The chart is laid out at its rendered width, so text keeps its size on any screen.
const container = useTemplateRef("container");
const { width: measured } = useElementSize(container);
const width = computed(() => Math.max(900, Math.round(measured.value) || SANKEY_SIZE.width));
const layout = computed(() => layoutSankey(props.scenario, true, width.value));
const LABEL_GAP = 34;
// The layout leaves room above the chart for column headers, which the card doesn't show.
const shift = SANKEY_SIZE.top - TOP;

const hovered = ref<FlowNodeId[]>([]);
const selected = ref<SankeyNode>();
const tip = ref<ChartTip>();
const focus = computed(() =>
  hovered.value.length ? hovered.value : selected.value ? [selected.value.id] : props.highlight,
);
const isLit = (...ids: FlowNodeId[]) =>
  !focus.value.length || ids.some((id) => focus.value.includes(id));
const nodeLit = (id: FlowNodeId) => !focus.value.length || focus.value.includes(id);

watch(
  () => [props.scenario, props.view],
  () => (selected.value = undefined),
);
onKeyStroke("Escape", () => (selected.value = undefined));

const kW = (value: number) => value.toFixed(1);

const moduleOf = (id: FlowNodeId) => (props.view === "module" ? NODE_BY_ID[id].module : undefined);

const nameOf = (node: SankeyNode) => {
  const module = moduleOf(node.id);
  return module ? t(`modules.${module}`) : t(`nodes.${node.id}`);
};

const copOf = (node: SankeyNode) => {
  if (node.role === "conversion") {
    const useful = layout.value.links
      .filter((l) => l.source === node.id && l.target !== "loss" && l.target !== "unmeasured")
      .reduce((sum, l) => sum + l.kW, 0);
    return node.inflow ? useful / node.inflow : undefined;
  }
  const kWe = props.scenario.electricity[node.id];
  return kWe && node.value ? node.value / kWe : undefined;
};

const detailOf = (node: SankeyNode) => {
  const value = t("kW", { value: kW(node.value) });
  if (node.lost) {
    return `−${value}`;
  }
  if (node.members.length) {
    return `${value} · ${t("sankey.assets", { count: String(node.members.length) })}`;
  }
  const cop = props.view === "asset" ? copOf(node) : undefined;
  return cop ? `${value} · ${t("sankey.cop", { value: cop.toFixed(1) })}` : value;
};

// Labels at the sides sit beside their node, pushed apart where small nodes crowd together.
const sideLabels = computed(() =>
  [0, 3].flatMap((column) => {
    const nodes = layout.value.nodes.filter((n) => n.column === column);
    const ys = spreadLabels(
      nodes.map((n) => n.y - shift + n.height / 2),
      LABEL_GAP,
      TOP + 8,
      height - shift - 12,
    );
    return nodes.map((node, i) => ({ node, y: ys[i], anchor: column === 0 ? "end" : "start" }));
  }),
);
const middleNodes = computed(() =>
  layout.value.nodes.filter((n) => n.column === 1 || n.column === 2),
);

const labelX = (node: SankeyNode) => (node.column === 0 ? node.x - 10 : node.x + nodeWidth + 10);

const roleOfEnd = (id: FlowNodeId, lost?: boolean): FlowRole =>
  lost ? "loss" : NODE_BY_ID[id].role;

const gradientId = (i: number) => `${uid}-band-${i}`;

const bandTip = (link: SankeyLink, event: MouseEvent): ChartTip => ({
  key: `${link.source}-${link.target}`,
  title: `${t(`nodes.${link.source}`)} → ${t(`nodes.${link.target}`)}`,
  detail: t("kW", { value: kW(link.kW) }),
  x: event.clientX,
  y: event.clientY,
});

const select = (node: SankeyNode) => {
  const module = moduleOf(node.id);
  if (module) {
    router.push({ name: "thrs/mimics", params: { module } });
    return;
  }
  selected.value = selected.value?.id === node.id ? undefined : node;
};
</script>

<template>
  <div class="relative">
    <div
      ref="container"
      class="w-full overflow-x-auto"
    >
      <svg
        :viewBox="`0 ${shift} ${width} ${height - shift}`"
        :width="width"
        :height="height - shift"
        class="text-foreground"
        role="img"
        :aria-label="t('sankey.label')"
        @mouseleave="((hovered = []), (tip = undefined))"
      >
        <defs>
          <linearGradient
            v-for="(link, i) in layout.links"
            :id="gradientId(i)"
            :key="i"
          >
            <stop
              offset="0.08"
              :stop-color="ROLE_COLOR[roleOfEnd(link.source, link.lost)]"
            />
            <stop
              offset="0.92"
              :stop-color="ROLE_COLOR[roleOfEnd(link.target)]"
            />
          </linearGradient>
        </defs>

        <g>
          <path
            v-for="(link, i) in layout.links"
            :key="i"
            :d="link.path"
            :fill="`url(#${gradientId(i)})`"
            :fill-opacity="
              isLit(link.source, link.target) ? (link.target === 'unmeasured' ? 0.25 : 0.42) : 0.08
            "
            class="transition-[fill-opacity] duration-200"
            @mouseenter="
              (event) => ((hovered = [link.source, link.target]), (tip = bandTip(link, event)))
            "
            @mouseleave="tip = undefined"
          />
        </g>

        <g
          v-for="node in layout.nodes"
          :key="node.id"
          class="cursor-pointer transition-opacity duration-200 outline-none"
          :opacity="nodeLit(node.id) ? 1 : 0.35"
          tabindex="0"
          role="button"
          :aria-label="nameOf(node)"
          :aria-expanded="moduleOf(node.id) ? undefined : selected?.id === node.id"
          @mouseenter="hovered = [node.id]"
          @click="select(node)"
          @keydown.enter.space.prevent="select(node)"
        >
          <rect
            v-if="selected?.id === node.id"
            :x="node.x - 4"
            :y="node.y - 4"
            :width="nodeWidth + 8"
            :height="Math.max(node.height, 3) + 8"
            rx="5"
            fill="none"
            class="stroke-brand"
            stroke-width="2"
          />
          <rect
            :x="node.x"
            :y="node.y"
            :width="nodeWidth"
            :height="node.height"
            rx="2"
            :fill="
              node.value
                ? node.lost
                  ? ROLE_COLOR.loss
                  : ROLE_COLOR[node.role]
                : 'var(--color-neutral-grey-500)'
            "
            :fill-opacity="node.role === 'unmeasured' ? 0.35 : 1"
            :stroke="node.role === 'unmeasured' ? ROLE_COLOR.unmeasured : undefined"
            :stroke-dasharray="node.role === 'unmeasured' ? '3 3' : undefined"
          />
          <rect
            v-if="node.role === 'buffer' && node.inflow > node.outflow"
            :x="node.x"
            :y="node.y + node.height - ((node.inflow - node.outflow) / node.value) * node.height"
            :width="nodeWidth"
            :height="((node.inflow - node.outflow) / node.value) * node.height"
            fill="white"
            fill-opacity="0.45"
          />
        </g>

        <g
          v-for="{ node, y, anchor } in sideLabels"
          :key="`label-${node.id}`"
          class="pointer-events-none"
        >
          <template v-if="node.value">
            <text
              :x="labelX(node)"
              :y="y - 2"
              :text-anchor="anchor"
              class="fill-foreground text-sm"
            >
              {{ nameOf(node) }}
            </text>
            <text
              :x="labelX(node)"
              :y="y + 13"
              :text-anchor="anchor"
              class="fill-muted-foreground text-[11px]"
            >
              {{ detailOf(node) }}
            </text>
          </template>
          <text
            v-else
            :x="labelX(node)"
            :y="y + 4"
            :text-anchor="anchor"
            class="fill-muted-foreground text-[11px]"
          >
            {{ nameOf(node) }}
          </text>
        </g>

        <g
          v-for="node in middleNodes"
          :key="`label-${node.id}`"
          class="pointer-events-none"
        >
          <text
            :x="node.x - 2"
            :y="node.y - 20"
            class="fill-foreground text-sm"
          >
            {{ nameOf(node) }}
          </text>
          <text
            :x="node.x - 2"
            :y="node.y - 6"
            class="fill-muted-foreground text-[11px]"
          >
            {{ detailOf(node) }}
          </text>
          <text
            v-if="node.role === 'buffer' && Math.abs(node.inflow - node.outflow) >= 0.05"
            :x="node.x + nodeWidth + 6"
            :y="node.y + node.height - 4"
            class="fill-thermalflows-buffer-foreground text-[11px]"
          >
            {{
              node.inflow > node.outflow
                ? t("sankey.stored", { value: kW(node.inflow - node.outflow) })
                : t("sankey.fromStorage", { value: kW(node.outflow - node.inflow) })
            }}
          </text>
        </g>
      </svg>
    </div>

    <NodeDetails
      v-if="selected"
      :node="selected"
      :scenario="scenario"
      :links="layout.links"
      :name="nameOf(selected)"
      :cop="copOf(selected)"
      :style="
        selected.column === 3
          ? { right: `${width - selected.x + 40}px` }
          : { left: `${selected.x + nodeWidth + 40}px` }
      "
      class="absolute top-0"
      @close="selected = undefined"
    />

    <ChartTooltip :tip="tip" />
  </div>
</template>
