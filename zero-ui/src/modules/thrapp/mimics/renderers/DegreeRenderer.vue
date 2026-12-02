<script setup lang="ts">
import { FieldRenderer, FieldRendererProps } from ".";

/** An angle in whole degrees, such as "120°"; `formatOptions` add to that, e.g. for decimals. */
const props = defineProps<FieldRendererProps<number>>();
</script>

<template>
  <FieldRenderer.Number
    v-bind="props"
    :format-options="{
      style: 'unit',
      unit: 'degree',
      unitDisplay: 'narrow',
      ...props.formatOptions,
    }"
    dense
  />
</template>
