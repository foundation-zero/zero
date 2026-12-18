<script setup lang="ts">
import { Switch } from "@/components/ui/switch";
import { tScoped } from "@/modules/common/lib/utils";
import { useElementSize } from "@vueuse/core";
import { computed, ref, useId, useTemplateRef } from "vue";
import { useRouter } from "vue-router";
import ChartTooltip from "./ChartTooltip.vue";
import { MODULE_SANKEY, ROLE_COLOR, SANKEY_SIZE } from "./thermal-flows.consts";
import {
  ChartTip,
  FlowNodeId,
  ModuleSankeyLink,
  ModuleSankeyNode,
  Scenario,
} from "./thermal-flows.types";
import { layoutModuleSankey, spreadLabels } from "./thermal-flows.utils";

/** The module view: every module once, from the sources through the circuits to consumption. */
const props = defineProps<{
  scenario: Scenario;
  /** Assets picked in the explore section; the nodes holding them stay bright. */
  highlight: FlowNodeId[];
}>();

/** Whether the first column shows the assets that feed each capture module. */
const sources = defineModel<boolean>("sources", { required: true });

const t = tScoped("thrapp.views.thermalFlows");
const router = useRouter();
const uid = useId();

const { nodeWidth } = SANKEY_SIZE;
const { height, top, bottom } = MODULE_SANKEY;
const LABEL_GAP = 34;
const GENERATOR_LABEL_GAP = 28;

const container = useTemplateRef("container");
const { width: measured } = useElementSize(container);
const width = computed(() =>
  Math.max(
    MODULE_SANKEY.minWidth[sources.value ? "sources" : "modules"],
    Math.round(measured.value) || 0,
  ),
);
const layout = computed(() => layoutModuleSankey(props.scenario, sources.value, width.value));
const lastColumn = computed(() => layout.value.columnX.length - 1);

const hovered = ref<string[]>([]);
const tip = ref<ChartTip>();
const focus = computed(() =>
  hovered.value.length
    ? hovered.value
    : layout.value.nodes
        .filter((n) => n.assets.some((asset) => props.highlight.includes(asset)))
        .map((n) => n.id),
);
const isLit = (...ids: string[]) =>
  !focus.value.length || ids.some((id) => focus.value.includes(id));

const kW = (value: number) => value.toFixed(1);
const nameOf = (id: string) => {
  const node = layout.value.nodes.find((n) => n.id === id);
  return node ? t(node.label) : id;
};

const detailOf = (node: ModuleSankeyNode) => {
  const value = kW(node.value);
  if (node.id === "end:storage") {
    const modules = layout.value.links.filter((l) => l.target === node.id).map((l) => l.source);
    return t("moduleView.into", { value, modules: modules.map(nameOf).join(", ") });
  }
  if (node.id === "source:fromStorage") {
    const modules = layout.value.links.filter((l) => l.source === node.id).map((l) => l.target);
    return t("moduleView.from", { value, modules: modules.map(nameOf).join(", ") });
  }
  return t("kW", { value });
};

const isStorage = (node: ModuleSankeyNode) =>
  node.id === "end:storage" || node.id === "source:fromStorage";

// The first and last columns are labelled beside their nodes, pushed apart where they crowd.
const sideLabels = computed(() =>
  [0, lastColumn.value].flatMap((column) => {
    const nodes = layout.value.nodes.filter(
      (n) => n.kind !== "generator" && n.x === layout.value.columnX[column],
    );
    const ys = spreadLabels(
      nodes.map((n) => n.y + n.height / 2),
      LABEL_GAP,
      top,
      height - bottom,
    );
    return nodes.map((node, i) => ({
      node,
      y: ys[i],
      x: column ? node.x + nodeWidth + 10 : node.x - 10,
      anchor: column ? "start" : "end",
    }));
  }),
);
const middleNodes = computed(() =>
  layout.value.nodes.filter(
    (n) =>
      n.kind !== "generator" &&
      n.x !== layout.value.columnX[0] &&
      n.x !== layout.value.columnX[lastColumn.value],
  ),
);
// Generators are labelled before their stub; stubs for one module stack, so their labels spread.
const generatorLabels = computed(() => {
  const generators = layout.value.nodes.filter((n) => n.kind === "generator");
  const ys = spreadLabels(
    generators.map((n) => n.y + n.height / 2),
    GENERATOR_LABEL_GAP,
    top,
    height - bottom,
  );
  return generators.map((node, i) => ({ node, y: ys[i] }));
});

const gradientId = (i: number) => `${uid}-module-band-${i}`;

const bandTip = (link: ModuleSankeyLink, event: MouseEvent): ChartTip => ({
  key: `${link.source}-${link.target}`,
  title: `${nameOf(link.source)} → ${nameOf(link.target)}`,
  detail: t("kW", { value: kW(link.kW) }),
  x: event.clientX,
  y: event.clientY,
});

const open = (node: ModuleSankeyNode) => {
  if (node.module) {
    router.push({ name: "thrs/mimics", params: { module: node.module } });
  }
};
</script>

<template>
  <div class="relative">
    <div
      ref="container"
      class="w-full overflow-x-auto"
    >
      <div
        class="relative h-7 text-xs font-medium tracking-wide text-muted-foreground uppercase"
        :style="{ width: `${width}px` }"
      >
        <label
          class="absolute top-0 left-0 flex cursor-pointer items-center gap-2"
          :title="t('moduleView.sourcesToggle')"
        >
          {{ t("moduleView.headers.sources") }}
          <Switch
            v-model="sources"
            :aria-label="t('moduleView.sourcesToggle')"
          />
        </label>
        <span
          v-for="header in layout.headers.filter((h) => h.key !== 'sources')"
          :key="header.key"
          class="absolute top-0"
          :style="{ left: `${header.x}px` }"
        >
          {{ t(`moduleView.headers.${header.key}`) }}
        </span>
      </div>
      <svg
        :viewBox="`0 0 ${width} ${height}`"
        :width="width"
        :height="height"
        class="text-foreground"
        role="img"
        :aria-label="t('moduleView.label')"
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
              :stop-color="ROLE_COLOR[link.sourceRole]"
            />
            <stop
              offset="0.92"
              :stop-color="ROLE_COLOR[link.targetRole]"
            />
          </linearGradient>
        </defs>

        <g>
          <path
            v-for="(link, i) in layout.links"
            :key="`${link.source}-${link.target}`"
            :d="link.path"
            :fill="`url(#${gradientId(i)})`"
            :fill-opacity="
              isLit(link.source, link.target)
                ? link.target === 'end:unmeasured'
                  ? 0.25
                  : 0.42
                : 0.08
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
          class="transition-opacity duration-200 outline-none"
          :class="node.module && 'cursor-pointer'"
          :opacity="isLit(node.id) ? 1 : 0.35"
          :tabindex="node.module ? 0 : undefined"
          :role="node.module ? 'link' : undefined"
          :aria-label="t(node.label)"
          @mouseenter="hovered = [node.id]"
          @click="open(node)"
          @keydown.enter.space.prevent="open(node)"
        >
          <rect
            :x="node.x"
            :y="node.y"
            :width="nodeWidth"
            :height="node.height"
            rx="2"
            :fill="node.value ? ROLE_COLOR[node.role] : 'var(--color-neutral-grey-500)'"
            :fill-opacity="node.role === 'unmeasured' ? 0.35 : 1"
            :stroke="node.role === 'unmeasured' ? ROLE_COLOR.unmeasured : undefined"
            :stroke-dasharray="node.role === 'unmeasured' ? '3 3' : undefined"
          />
          <rect
            v-if="isStorage(node)"
            :x="node.x"
            :y="node.y"
            :width="nodeWidth"
            :height="node.height"
            rx="2"
            fill="white"
            fill-opacity="0.45"
          />
        </g>

        <g
          v-for="{ node, x, y, anchor } in sideLabels"
          :key="`label-${node.id}`"
          class="pointer-events-none"
        >
          <template v-if="node.value">
            <text
              :x="x"
              :y="y - 2"
              :text-anchor="anchor"
              class="fill-foreground text-sm"
            >
              {{ t(node.label) }}
            </text>
            <text
              :x="x"
              :y="y + 13"
              :text-anchor="anchor"
              class="text-[11px]"
              :class="
                isStorage(node) ? 'fill-thermalflows-buffer-foreground' : 'fill-muted-foreground'
              "
            >
              {{ detailOf(node) }}
            </text>
          </template>
          <text
            v-else
            :x="x"
            :y="y + 4"
            :text-anchor="anchor"
            class="fill-muted-foreground text-[11px]"
          >
            {{ t(node.label) }}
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
            {{ t(node.label) }}
          </text>
          <text
            :x="node.x - 2"
            :y="node.y - 6"
            class="fill-muted-foreground text-[11px]"
          >
            {{ node.value ? detailOf(node) : "" }}
          </text>
        </g>

        <!-- A halo in the card colour keeps generator labels legible over the bands they cross. -->
        <g
          v-for="{ node, y } in generatorLabels"
          :key="`label-${node.id}`"
          class="pointer-events-none stroke-card [paint-order:stroke]"
          stroke-width="4"
          stroke-linejoin="round"
        >
          <text
            :x="node.x - 8"
            :y="y - 2"
            text-anchor="end"
            class="fill-foreground text-xs"
          >
            {{ t(node.label) }}
          </text>
          <text
            :x="node.x - 8"
            :y="y + 11"
            text-anchor="end"
            class="fill-muted-foreground text-[11px]"
          >
            {{ detailOf(node) }}
          </text>
        </g>
      </svg>
    </div>

    <ChartTooltip :tip="tip" />
  </div>
</template>
