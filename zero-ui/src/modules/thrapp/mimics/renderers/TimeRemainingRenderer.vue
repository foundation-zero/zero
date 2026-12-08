<script setup lang="ts">
import { formatNumber } from "@/modules/common/lib/utils.ts";
import { computed } from "vue";
import { FieldRenderer, FieldRendererProps } from ".";
import { getFieldValue } from "../providers";
import { useTranslations } from "../tooltips";

const props = withDefaults(defineProps<FieldRendererProps<number>>(), { format: formatNumber.int });

const { units } = useTranslations();
const fieldValue = getFieldValue<number>();
const total = computed(() => (props.value !== undefined ? props.value : fieldValue.value) ?? 0);

// Seconds only under a minute: "1 h 5 min", "5 min", "45 s".
const seconds = (value: number) => value % 60;
const minutes = (value: number) => Math.floor((value % 3600) / 60);
const hours = (value: number) => Math.floor(value / 3600);
</script>

<template>
  <span class="flex items-center gap-1">
    <FieldRenderer.Number
      v-if="total >= 3600"
      v-bind="props"
      :unit="units('hours')"
      :transform="hours"
    />
    <FieldRenderer.Number
      v-if="total >= 60"
      v-bind="props"
      :unit="units('minutes')"
      :transform="minutes"
    />
    <FieldRenderer.Number
      v-else
      v-bind="props"
      :unit="units('seconds')"
      :transform="seconds"
    />
  </span>
</template>
