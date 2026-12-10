<script setup lang="ts">
import { formatInt } from "@/modules/common/lib/utils";
import { useI18n } from "vue-i18n";
import { WindCondition, WindConditionLabel, WindConditionValue } from ".";

const { t } = useI18n();

defineProps<{ awa?: number; aws?: number }>();

// A missing value shows as a dash, so it can't pass for calm.
const format = (value: number | undefined) => (value === undefined ? "–" : formatInt(value));
</script>

<template>
  <div
    class="flex h-9 min-w-45 items-center justify-center gap-2 rounded-sm bg-background px-2 py-1 text-sm font-medium tracking-normal"
  >
    <WindCondition>
      <WindConditionLabel>{{ t("loads.components.awaSelector.short") }}:</WindConditionLabel>
      <WindConditionValue>{{ format(awa) }}&deg;</WindConditionValue>
    </WindCondition>
    <WindCondition>
      <WindConditionLabel>{{ t("loads.components.awsSelector.short") }}:</WindConditionLabel>
      <WindConditionValue
        >{{ format(aws) }} {{ t("loads.components.awsSelector.unit") }}</WindConditionValue
      >
    </WindCondition>
  </div>
</template>
