<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import { ToggleGroupItem } from "@/components/ui/toggle-group";
import { tScoped } from "@/modules/common/lib/utils";
import { RiArrowLeftSLine, RiArrowRightSLine, RiCheckLine } from "@remixicon/vue";
import { computed, ref, watch } from "vue";
import JoinedToggle from "./JoinedToggle.vue";
import { DateRange, TimeRange } from "./thermal-flows.types";
import { formatDateRange, rangeDays } from "./thermal-flows.utils";

/**
 * Live, the last 24 hours, or a range picked from presets or a calendar, as "Pick dates" in the
 * header sketches. A picked range of days sets `dates`; the page reads it as a week.
 */
defineOptions({ inheritAttrs: false });

const range = defineModel<TimeRange>({ required: true });
const dates = defineModel<DateRange | null>("dates", { required: true });

const t = tScoped("thrapp.views.thermalFlows");

type Choice = "live" | "day" | "pick";
type Preset = "today" | "week" | "custom";

const open = ref(false);

// The toggle shows Live and Last 24 h as themselves; everything else is under Pick dates.
const choice = computed<Choice>({
  get: () =>
    dates.value || (range.value !== "live" && range.value !== "day") ? "pick" : range.value,
  set: (value) => {
    // Pick dates only opens the popover; the range changes when a preset or Apply is chosen.
    if (value !== "pick") {
      range.value = value;
      dates.value = null;
    }
  },
});

const pickLabel = computed(() => {
  if (dates.value) {
    return formatDateRange(dates.value);
  }
  return choice.value === "pick" ? t(`timePicker.${range.value}`) : t("timePicker.pick");
});

const startOfDay = (date: Date) => new Date(date.getFullYear(), date.getMonth(), date.getDate());
const today = startOfDay(new Date());

// The calendar's own state while the popover is open; Apply hands it to the page.
const draft = ref<{ from: Date; to: Date | null } | null>(null);
const month = ref(new Date(today.getFullYear(), today.getMonth(), 1));

watch(open, (isOpen) => {
  if (isOpen) {
    custom.value = false;
    draft.value = dates.value ? { ...dates.value } : null;
    const shown = dates.value?.to ?? today;
    month.value = new Date(shown.getFullYear(), shown.getMonth(), 1);
  }
});

// Custom range is chosen before any day is: it only says the calendar is in use.
const custom = ref(false);

const preset = computed<Preset | null>(() => {
  if (custom.value || draft.value || dates.value) {
    return "custom";
  }
  return range.value === "today" || range.value === "week" ? range.value : null;
});

const PRESETS: Preset[] = ["today", "week", "custom"];

// Today and Last 7 days apply at once; Custom range waits for two days and Apply.
const choosePreset = (value: Preset) => {
  if (value === "custom") {
    custom.value = true;
    return;
  }
  range.value = value;
  dates.value = null;
  open.value = false;
};

const monthLabel = computed(() =>
  new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric" }).format(month.value),
);
const WEEKDAYS = ["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"];

// Weeks start on Monday; blanks fill the days before the 1st.
const days = computed(() => {
  const first = month.value;
  const count = new Date(first.getFullYear(), first.getMonth() + 1, 0).getDate();
  const blanks = (first.getDay() + 6) % 7;
  return [
    ...Array.from({ length: blanks }, () => null),
    ...Array.from(
      { length: count },
      (_, i) => new Date(first.getFullYear(), first.getMonth(), i + 1),
    ),
  ];
});

const canGoNext = computed(
  () => new Date(month.value.getFullYear(), month.value.getMonth() + 1, 1) <= today,
);
const shiftMonth = (by: number) => {
  month.value = new Date(month.value.getFullYear(), month.value.getMonth() + by, 1);
};

const dayState = (day: Date) => {
  const from = draft.value?.from;
  const to = draft.value?.to ?? from;
  const time = day.getTime();
  return {
    future: day > today,
    edge: time === from?.getTime() || time === to?.getTime(),
    inRange: !!from && !!to && time > from.getTime() && time < to.getTime(),
  };
};

// The first click starts a range, the second ends it; a third starts again.
const pickDay = (day: Date) => {
  const current = draft.value;
  if (!current || current.to) {
    draft.value = { from: day, to: null };
  } else if (day < current.from) {
    draft.value = { from: day, to: current.from };
  } else {
    draft.value = { from: current.from, to: day };
  }
};

const complete = computed(() =>
  draft.value?.to ? { from: draft.value.from, to: draft.value.to } : null,
);

const apply = () => {
  if (complete.value) {
    dates.value = complete.value;
    range.value = "week";
    open.value = false;
  }
};
</script>

<template>
  <Popover v-model:open="open">
    <!-- The popover renders no element of its own, so the page's classes go to the toggle. -->
    <JoinedToggle
      v-bind="$attrs"
      v-model="choice"
      :label="t('timePicker.label')"
      :options="[
        { value: 'live', label: t('timePicker.live') },
        { value: 'day', label: t('timePicker.day') },
      ]"
    >
      <template #after="{ itemClass }">
        <!-- The trigger's data-state (open, closed) replaces the item's on, so the class says it. -->
        <PopoverTrigger as-child>
          <ToggleGroupItem
            value="pick"
            :class="[itemClass, choice === 'pick' && 'bg-foreground text-inverse-foreground']"
          >
            {{ pickLabel }}
          </ToggleGroupItem>
        </PopoverTrigger>
      </template>
    </JoinedToggle>
    <PopoverContent
      align="start"
      class="flex w-auto gap-0 p-0 max-sm:flex-col"
    >
      <ul
        class="flex w-44 flex-col gap-0.5 p-1 max-sm:w-full max-sm:border-b max-sm:border-inverse-border-subtle sm:border-r sm:border-inverse-border-subtle"
      >
        <li
          v-for="value in PRESETS"
          :key="value"
        >
          <button
            type="button"
            class="flex w-full items-center justify-between rounded-md px-3 py-2 text-left text-sm outline-none hover:bg-accent hover:text-accent-foreground focus-visible:ring-2 focus-visible:ring-brand"
            :class="preset === value && 'bg-accent text-accent-foreground'"
            @click="choosePreset(value)"
          >
            {{ t(`timePicker.${value}`) }}
            <RiCheckLine
              v-if="preset === value"
              class="size-4"
            />
          </button>
        </li>
      </ul>

      <div class="flex flex-col gap-3 p-4">
        <div class="flex items-center justify-between">
          <Button
            variant="ghost"
            size="icon"
            class="size-7"
            :aria-label="t('timePicker.previous')"
            @click="shiftMonth(-1)"
          >
            <RiArrowLeftSLine />
          </Button>
          <span class="text-sm font-medium">{{ monthLabel }}</span>
          <Button
            variant="ghost"
            size="icon"
            class="size-7"
            :disabled="!canGoNext"
            :aria-label="t('timePicker.next')"
            @click="shiftMonth(1)"
          >
            <RiArrowRightSLine />
          </Button>
        </div>

        <div class="grid grid-cols-7 gap-y-1 text-center text-xs">
          <span
            v-for="weekday in WEEKDAYS"
            :key="weekday"
            class="pb-1 text-disabled-foreground"
          >
            {{ weekday }}
          </span>
          <template
            v-for="(day, i) in days"
            :key="i"
          >
            <span v-if="!day" />
            <button
              v-else
              type="button"
              class="h-8 w-9 tabular-nums outline-none focus-visible:ring-2 focus-visible:ring-brand disabled:opacity-35"
              :class="{
                'text-brand-foreground rounded-md bg-brand font-medium': dayState(day).edge,
                'bg-brand-muted': dayState(day).inRange,
                'rounded-md hover:bg-accent': !dayState(day).edge && !dayState(day).inRange,
              }"
              :disabled="dayState(day).future"
              @click="pickDay(day)"
            >
              {{ day.getDate() }}
            </button>
          </template>
        </div>

        <div class="flex items-center justify-between gap-4 text-xs">
          <span class="text-disabled-foreground">
            {{
              complete
                ? t("timePicker.summary", {
                    range: formatDateRange(complete),
                    count: String(rangeDays(complete)),
                  })
                : t("timePicker.hint")
            }}
          </span>
          <div class="flex gap-1">
            <Button
              variant="ghost"
              size="sm"
              class="text-popover-foreground hover:bg-accent"
              @click="open = false"
            >
              {{ t("timePicker.cancel") }}
            </Button>
            <Button
              size="sm"
              :disabled="!complete"
              @click="apply"
            >
              {{ t("timePicker.apply") }}
            </Button>
          </div>
        </div>
      </div>
    </PopoverContent>
  </Popover>
</template>
