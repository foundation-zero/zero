<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { RiArrowDownSLine } from "@remixicon/vue";
import { computed, ref } from "vue";
import { ROLE_COLOR } from "./thermal-flows.consts";
import { FlowRole, FlowSummary, TimeRange } from "./thermal-flows.types";

/**
 * The page's totals under the navigation, as the "Totals bar" in the app screens. It reads as a
 * balance sheet, capture and generation in, buffer, use, loss and unmeasured out, and its
 * squares are the legend for the role colours of every chart on the page.
 */
const props = defineProps<{
  summary: FlowSummary;
  range: TimeRange;
  /** Replaces the range's own label, e.g. with picked dates or the hours the filters keep. */
  status?: string;
}>();

const t = tScoped("thrapp.views.thermalFlows");

// On a phone the bar shows Capture and Use, and opens the full list on tap.
const expanded = ref(false);

const kW = (value: number) => value.toFixed(1);

const items = computed(() => {
  const s = props.summary;
  const buffer = s.stored - s.fromStorage;
  const totals: { role: FlowRole; value: string; phone?: boolean }[] = [
    { role: "capture", value: t("kW", { value: kW(s.capture) }), phone: true },
    { role: "generation", value: t("kW", { value: kW(s.generation) }) },
    {
      role: "buffer",
      value: t("kW", { value: `${buffer < 0 ? "−" : "+"}${kW(Math.abs(buffer))}` }),
    },
    {
      role: "conversion",
      value: t("totals.conversion", { in: kW(s.conversionIn), out: kW(s.conversionOut) }),
    },
    { role: "use", value: t("kW", { value: kW(s.use) }), phone: true },
    { role: "loss", value: t("kW", { value: kW(s.loss) }) },
    { role: "unmeasured", value: t("kW", { value: kW(s.unmeasured) }) },
  ];
  return totals;
});
</script>

<template>
  <div
    class="flex items-start gap-x-7 gap-y-2 border-t border-border-subtle px-4 py-3.5 text-xs leading-3 md:px-6"
  >
    <ul
      class="flex flex-1 flex-wrap items-center gap-x-7 gap-y-2"
      :aria-label="t('totals.label')"
    >
      <li
        v-for="item in items"
        :key="item.role"
        class="flex items-center gap-1.5 whitespace-nowrap"
        :class="!item.phone && !expanded && 'max-sm:hidden'"
      >
        <span
          class="size-2.5 rounded-xs"
          :style="{ background: ROLE_COLOR[item.role] }"
        />
        <span class="text-muted-foreground">{{ t(`roles.${item.role}`) }}</span>
        <span class="font-semibold tabular-nums">{{ item.value }}</span>
      </li>
    </ul>
    <span class="flex items-center gap-1.5 whitespace-nowrap text-muted-foreground">
      <span
        v-if="range === 'live'"
        class="size-2 rounded-full bg-constructive"
      />
      {{ status ?? t(`totals.status.${range}`) }}
    </span>
    <button
      type="button"
      class="-my-1 rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-brand sm:hidden"
      :aria-expanded="expanded"
      :aria-label="t(expanded ? 'totals.less' : 'totals.more')"
      @click="expanded = !expanded"
    >
      <RiArrowDownSLine
        class="size-5 transition-transform"
        :class="expanded && 'rotate-180'"
      />
    </button>
  </div>
</template>
