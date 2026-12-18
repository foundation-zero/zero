<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { tScoped } from "@/modules/common/lib/utils";
import {
  RiAnchorLine,
  RiArrowDownSLine,
  RiCloseLine,
  RiCloudyLine,
  RiPlugLine,
  RiSailboatLine,
  RiShip2Line,
  RiSunCloudyLine,
  RiSunLine,
  RiWaterFlashLine,
  RiWindyLine,
} from "@remixicon/vue";
import { computed, type Component } from "vue";
import { FILTER_GROUPS, FILTER_OPTIONS, NO_FILTERS } from "./thermal-flows.consts";
import { Conditions, FilterGroup, FilterOption, Filters } from "./thermal-flows.types";
import { windBand } from "./thermal-flows.utils";

/**
 * The right side of the header, as "Range + one Filters panel" in the header sketches. Over a
 * range, one Filters button opens the three groups and the active filters show as chips. In Live
 * there is only one moment, so it shows the conditions now instead.
 */
const props = defineProps<{ live: boolean; conditions: Conditions }>();
const filters = defineModel<Filters>({ required: true });

const t = tScoped("thrapp.views.thermalFlows");

const ICON: Partial<Record<FilterOption, Component>> = {
  sailing: RiSailboatLine,
  motoring: RiShip2Line,
  hydrogeneration: RiWaterFlashLine,
  anchor: RiAnchorLine,
  dock: RiPlugLine,
  sunny: RiSunLine,
  partlySunny: RiSunCloudyLine,
  cloudy: RiCloudyLine,
};

const isWind = (option: FilterOption) => FILTER_OPTIONS.wind.includes(option);

const now = computed(() => {
  const { context, weather, windKn } = props.conditions;
  const band = windBand(windKn);
  return [
    { key: "context", icon: ICON[context], label: t(`filters.options.${context}`) },
    { key: "weather", icon: ICON[weather], label: t(`filters.options.${weather}`) },
    {
      key: "wind",
      icon: RiWindyLine,
      label: t("filters.windNow", {
        knots: String(windKn),
        band: t(`filters.options.${band}`),
      }),
    },
  ];
});

const chipLabel = (option: FilterOption) =>
  isWind(option)
    ? t("filters.windChip", {
        band: t(`filters.options.${option}`),
        hint: t(`filters.hints.${option}`),
      })
    : t(`filters.options.${option}`);

const chips = computed(() =>
  FILTER_GROUPS.flatMap((group) =>
    filters.value[group].map((option) => ({ group, option, label: chipLabel(option) })),
  ),
);

const toggle = (group: FilterGroup, option: FilterOption, on: boolean) => {
  const picked = filters.value[group].filter((value) => value !== option);
  // Keep the options in the panel's order, so the chips don't reshuffle.
  const next = on
    ? FILTER_OPTIONS[group].filter((value) => value === option || picked.includes(value))
    : picked;
  filters.value = { ...filters.value, [group]: next };
};
</script>

<template>
  <div
    v-if="live"
    class="flex flex-wrap items-center gap-2 text-xs"
  >
    <span class="text-muted-foreground">{{ t("filters.now") }}</span>
    <span
      v-for="item in now"
      :key="item.key"
      class="flex h-7 items-center gap-1.5 rounded-md border border-border-subtle bg-muted px-2"
    >
      <component
        :is="item.icon"
        class="size-3.5 text-muted-foreground"
      />
      {{ item.label }}
    </span>
  </div>

  <div
    v-else
    class="flex flex-wrap items-center gap-2 text-xs"
  >
    <span
      v-for="chip in chips"
      :key="chip.option"
      class="flex h-7 items-center gap-1 rounded-md border border-border-subtle bg-muted pr-1 pl-2"
    >
      {{ chip.label }}
      <button
        type="button"
        class="rounded-sm p-0.5 text-muted-foreground outline-none hover:text-foreground focus-visible:ring-2 focus-visible:ring-brand"
        :aria-label="t('filters.remove', { filter: chip.label })"
        @click="toggle(chip.group, chip.option, false)"
      >
        <RiCloseLine class="size-3.5" />
      </button>
    </span>
    <Button
      v-if="chips.length"
      variant="ghost"
      size="sm"
      class="h-7 px-2 text-xs"
      @click="filters = NO_FILTERS"
    >
      {{ t("filters.clear") }}
    </Button>

    <Popover>
      <PopoverTrigger as-child>
        <Button
          variant="secondary"
          size="sm"
          class="h-8"
        >
          {{
            chips.length ? t("filters.count", { count: String(chips.length) }) : t("filters.label")
          }}
          <RiArrowDownSLine />
        </Button>
      </PopoverTrigger>
      <PopoverContent
        align="end"
        class="w-72 p-1"
      >
        <section
          v-for="group in FILTER_GROUPS"
          :key="group"
          class="border-inverse-border-subtle py-1 not-first:border-t"
        >
          <h3
            class="px-3 pt-2 pb-1 text-[0.6875rem] font-medium tracking-wide text-disabled-foreground uppercase"
          >
            {{ t(`filters.groups.${group}`) }}
          </h3>
          <label
            v-for="option in FILTER_OPTIONS[group]"
            :key="option"
            class="flex cursor-pointer items-center gap-2.5 rounded-md px-3 py-1.5 text-sm hover:bg-accent hover:text-accent-foreground"
          >
            <Checkbox
              :model-value="filters[group].includes(option)"
              @update:model-value="(on) => toggle(group, option, on === true)"
            />
            <component
              :is="ICON[option] ?? RiWindyLine"
              class="size-4 opacity-60"
            />
            {{ t(`filters.options.${option}`) }}
            <span
              v-if="isWind(option)"
              class="ml-auto text-xs opacity-60"
            >
              {{ t(`filters.hints.${option}`) }}
            </span>
          </label>
        </section>
      </PopoverContent>
    </Popover>
  </div>
</template>
