<script setup lang="ts">
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { tScoped } from "@/modules/common/lib/utils";
import { RiCloseLine, RiNodeTree } from "@remixicon/vue";
import { computed } from "vue";
import { useRouter } from "vue-router";
import { NODE_BY_ID } from "./thermal-flows.consts";
import { SankeyLink, SankeyNode, Scenario } from "./thermal-flows.types";
import { bufferNet } from "./thermal-flows.utils";

/** The grouped asset modal for a Sankey node: its heat, electricity, COP and flows. */
const props = defineProps<{
  node: SankeyNode;
  scenario: Scenario;
  links: SankeyLink[];
  name: string;
  cop?: number;
}>();

const emit = defineEmits<{ close: [] }>();

const t = tScoped("thrapp.views.thermalFlows");
const router = useRouter();

const kW = (value: number) => t("kW", { value: value.toFixed(1) });

const module = computed(() => NODE_BY_ID[props.node.id].module);
const kWe = computed(() => props.scenario.electricity[props.node.id]);
const buffer = computed(() =>
  props.node.id === "pcm" || props.node.id === "dhw"
    ? {
        ...props.scenario.buffers[props.node.id],
        net: bufferNet(props.scenario.flows)[props.node.id],
      }
    : undefined,
);
const flowsIn = computed(() => props.links.filter((l) => l.target === props.node.id));
const flowsOut = computed(() => props.links.filter((l) => l.source === props.node.id));

const openMimic = () => {
  if (module.value) {
    router.push({ name: "thrs/mimics", params: { module: module.value } });
  }
};
</script>

<template>
  <aside
    class="z-20 flex w-80 flex-col gap-4 rounded-xl border border-border bg-card p-5 text-sm text-card-foreground shadow-xl"
    role="dialog"
    :aria-label="name"
  >
    <header class="flex items-start justify-between gap-3">
      <div>
        <h3 class="font-headers text-xl">{{ name }}</h3>
        <Badge
          class="mt-1"
          :variant="node.value ? 'constructive' : 'secondary'"
        >
          {{ node.value ? t("details.active") : t("details.idle") }}
        </Badge>
      </div>
      <Button
        variant="ghost"
        size="icon"
        class="-mt-1 -mr-2 size-8"
        :aria-label="t('details.close')"
        @click="emit('close')"
      >
        <RiCloseLine class="size-5" />
      </Button>
    </header>

    <dl class="grid grid-cols-[1fr_auto] gap-x-4 gap-y-1.5 tabular-nums">
      <dt class="text-muted-foreground">{{ t("details.heat") }}</dt>
      <dd class="text-right">{{ kW(node.value) }}</dd>
      <template v-if="kWe">
        <dt class="text-muted-foreground">{{ t("details.electricity") }}</dt>
        <dd class="text-right">{{ t("kWe", { value: kWe.toFixed(2) }) }}</dd>
      </template>
      <template v-if="cop">
        <dt class="text-muted-foreground">{{ t("generation.cop") }}</dt>
        <dd class="text-right text-brand">{{ cop.toFixed(1) }}</dd>
      </template>
      <template v-if="buffer">
        <dt class="text-muted-foreground">{{ t("details.stored") }}</dt>
        <dd class="text-right">
          {{ t("kWh", { value: String(buffer.storedKWh), capacity: String(buffer.capacityKWh) }) }}
        </dd>
        <template v-if="buffer.waterLevel !== undefined">
          <dt class="text-muted-foreground">{{ t("buffer.waterLevel") }}</dt>
          <dd class="text-right">
            {{ t("percent", { value: String(Math.round(buffer.waterLevel * 100)) }) }}
          </dd>
        </template>
      </template>
    </dl>

    <section
      v-for="[title, flows, end] in [
        [t('details.from'), flowsIn, 'source'],
        [t('details.to'), flowsOut, 'target'],
      ] as const"
      v-show="flows.length"
      :key="title"
    >
      <h4 class="mb-1.5 border-b border-border-subtle pb-1 text-xs text-muted-foreground">
        {{ title }}
      </h4>
      <ul class="flex flex-col gap-1 tabular-nums">
        <li
          v-for="flow in flows"
          :key="`${flow.source}-${flow.target}`"
          class="flex justify-between gap-3"
        >
          <span class="truncate">{{ t(`nodes.${flow[end]}`) }}</span>
          {{ kW(flow.kW) }}
        </li>
      </ul>
    </section>

    <p
      v-if="node.members.length"
      class="text-xs text-muted-foreground"
    >
      {{ node.members.map((member) => t(`nodes.${member}`)).join(", ") }}
    </p>

    <Button
      v-if="module"
      variant="outline"
      size="sm"
      class="self-start"
      @click="openMimic"
    >
      <RiNodeTree class="size-4" />
      {{ t("details.openMimic", { module: t(`modules.${module}`) }) }}
    </Button>
  </aside>
</template>
