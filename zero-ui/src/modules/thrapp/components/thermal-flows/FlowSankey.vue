<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { useElementSize } from "@vueuse/core";
import { computed, ref, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import { NODE_BY_ID, ROLE_COLOR, SANKEY_SIZE } from "./thermal-flows.consts";
import { FlowNodeId, SankeyNode, Scenario } from "./thermal-flows.types";
import { layoutSankey, spreadLabels } from "./thermal-flows.utils";

const props = defineProps<{
  scenario: Scenario;
  view: "asset" | "module";
  /** Nodes picked in the explore section; their bands stay bright. */
  highlight: FlowNodeId[];
}>();

const t = tScoped("thrapp.views.thermalFlows");
const router = useRouter();

const { height, nodeWidth } = SANKEY_SIZE;

// The chart is laid out at its rendered width, so text keeps its size on any screen.
const container = useTemplateRef("container");
const { width: measured } = useElementSize(container);
const width = computed(() => Math.max(900, Math.round(measured.value) || SANKEY_SIZE.width));
const layout = computed(() => layoutSankey(props.scenario, true, width.value));
const LABEL_GAP = 34;
const COLUMNS = ["sources", "buffer", "conversion", "outputs"];

const hovered = ref<FlowNodeId[]>([]);
const focus = computed(() => (hovered.value.length ? hovered.value : props.highlight));
const isLit = (...ids: FlowNodeId[]) =>
  !focus.value.length || ids.some((id) => focus.value.includes(id));
const nodeLit = (id: FlowNodeId) => !focus.value.length || focus.value.includes(id);

const kW = (value: number) => value.toFixed(1);

const moduleOf = (id: FlowNodeId) => (props.view === "module" ? NODE_BY_ID[id].module : undefined);

const nameOf = (node: SankeyNode) => {
  const module = moduleOf(node.id);
  return module ? t(`modules.${module}`) : t(`nodes.${node.id}`);
};

const detailOf = (node: SankeyNode) => {
  if (!node.value) {
    return t("sankey.idle");
  }
  if (node.lost) {
    return `−${t("kW", { value: kW(node.value) })} · ${t("sankey.losesHeat")}`;
  }
  if (node.members.length) {
    return `${t("kW", { value: kW(node.value) })} · ${t("sankey.assets", { count: String(node.members.length) })}`;
  }
  return t("kW", { value: kW(node.value) });
};

// Labels at the sides sit beside their node, pushed apart where small nodes crowd together.
const sideLabels = computed(() =>
  [0, 3].flatMap((column) => {
    const nodes = layout.value.nodes.filter((n) => n.column === column);
    const ys = spreadLabels(
      nodes.map((n) => n.y + n.height / 2),
      LABEL_GAP,
      SANKEY_SIZE.top + 8,
      height - 12,
    );
    return nodes.map((node, i) => ({ node, y: ys[i], anchor: column === 0 ? "end" : "start" }));
  }),
);
const middleNodes = computed(() =>
  layout.value.nodes.filter((n) => n.column === 1 || n.column === 2),
);

const labelX = (node: SankeyNode) => (node.column === 0 ? node.x - 10 : node.x + nodeWidth + 10);

const bandColor = (source: FlowNodeId, lost?: boolean) =>
  lost ? ROLE_COLOR.loss : ROLE_COLOR[NODE_BY_ID[source].role];

const openMimic = (id: FlowNodeId) => {
  const module = moduleOf(id);
  if (module) {
    router.push({ name: "thrs/mimics", params: { module } });
  }
};
</script>

<template>
  <div
    ref="container"
    class="w-full overflow-x-auto"
  >
    <svg
      :viewBox="`0 0 ${width} ${height}`"
      :width="width"
      :height="height"
      class="text-foreground"
      role="img"
      :aria-label="t('sankey.explain')"
      @mouseleave="hovered = []"
    >
      <text
        v-for="(column, i) in COLUMNS"
        :key="column"
        :x="i === 0 ? layout.columnX[0] + nodeWidth : layout.columnX[i]"
        y="12"
        :text-anchor="i === 0 ? 'end' : 'start'"
        class="fill-muted-foreground text-[11px] uppercase"
      >
        {{ t(`sankey.columns.${column}`) }}
      </text>

      <g>
        <path
          v-for="(link, i) in layout.links"
          :key="i"
          :d="link.path"
          :fill="bandColor(link.source, link.lost)"
          :fill-opacity="
            isLit(link.source, link.target) ? (link.target === 'unmeasured' ? 0.25 : 0.42) : 0.08
          "
          class="transition-[fill-opacity] duration-200"
          @mouseenter="hovered = [link.source, link.target]"
        >
          <title>
            {{
              t("sankey.band", {
                source: t(`nodes.${link.source}`),
                target: t(`nodes.${link.target}`),
                value: kW(link.kW),
              })
            }}
          </title>
        </path>
      </g>

      <g
        v-for="node in layout.nodes"
        :key="node.id"
        :class="[moduleOf(node.id) && 'cursor-pointer', 'transition-opacity duration-200']"
        :opacity="nodeLit(node.id) ? 1 : 0.35"
        @mouseenter="hovered = [node.id]"
        @click="openMimic(node.id)"
      >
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
        <title v-if="node.members.length">
          {{ node.members.map((m) => t(`nodes.${m}`)).join(", ") }}
        </title>
        <title v-else-if="moduleOf(node.id)">
          {{ t("sankey.openMimic", { module: t(`modules.${moduleOf(node.id)}`) }) }}
        </title>
      </g>

      <g
        v-for="{ node, y, anchor } in sideLabels"
        :key="`label-${node.id}`"
        class="pointer-events-none"
      >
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
</template>
