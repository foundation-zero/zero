<script setup lang="ts">
import { useI18n } from "vue-i18n";
import { useUnacknowledgedAlarmCount } from "./active-alarms-badge.utils";

const { t } = useI18n();
const count = useUnacknowledgedAlarmCount();
</script>

<template>
  <!-- Not the shared Badge: its destructive variant has dark text, hard to read in dark mode. -->
  <span
    v-if="count"
    class="flex h-7 min-w-7 items-center justify-center rounded-full bg-destructive px-2 text-sm font-semibold text-inverse-foreground tabular-nums ring-2 ring-background"
    data-testid="active-alarms-badge"
  >
    <span aria-hidden="true">{{ count }}</span>
    <span class="sr-only">{{ t("alarms.unacknowledgedCount", { count }, count) }}</span>
  </span>
</template>
