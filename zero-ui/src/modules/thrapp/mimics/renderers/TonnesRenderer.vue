<script setup lang="ts">
import { formatNumber } from "@/modules/common/lib/utils";
import { FieldRenderer, FieldRendererProps } from ".";
import { useTranslations } from "../tooltips";

/** A load in whole tonnes, such as "100 t". */
const props = withDefaults(defineProps<FieldRendererProps<number>>(), {
  format: formatNumber.int,
});

const { units } = useTranslations();
</script>

<template>
  <FieldRenderer.Number
    v-bind="props"
    class="gap-1"
    :unit="units('tonne')"
  />
</template>
