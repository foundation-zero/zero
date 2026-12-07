<script setup lang="ts">
import { formatNumber } from "@/modules/common/lib/utils";
import { FieldRenderer, FieldRendererProps } from ".";
import { useTranslations } from "../tooltips";

/** The air pressure in whole hectopascals, as barometers show it: "1013 hPa". */
const props = withDefaults(defineProps<FieldRendererProps<number>>(), {
  format: formatNumber(0, { useGrouping: false }),
});

const { units } = useTranslations();
</script>

<template>
  <FieldRenderer.Number
    v-bind="props"
    class="gap-1"
    :unit="units('hectopascal')"
  />
</template>
