<script setup lang="ts">
import type { ModuleField } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { getLiveValue, useConningData } from "../../lib/live.utils";
import { provideConningValues } from "../../lib/provider.utils";

/**
 * Shows each source's live value (see `withLive`), read for the whole page in one request every
 * second. Sources without one, and values that aren't sent, stay unknown.
 */
const data = useConningData();

provideConningValues((source: ModuleField) => {
  const live = getLiveValue(source);
  return live && computed(() => live(data.value));
});
</script>

<template>
  <slot />
</template>
