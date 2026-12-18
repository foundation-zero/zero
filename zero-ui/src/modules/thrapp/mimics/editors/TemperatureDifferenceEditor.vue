<script setup lang="ts">
import { FieldEditor, injectEditorRange, NumberEditorProps } from ".";
import { getFieldValue } from "../providers";

// A temperature difference is in K, which Intl has no unit for: the unit is shown beside the field.
const props = withDefaults(defineProps<NumberEditorProps>(), {});
const value = getFieldValue<number>();
const step = 0.5;
const range = injectEditorRange(step);
</script>

<template>
  <FieldEditor.Number
    v-bind="props"
    v-model="value"
    :min="range.min"
    :max="range.max"
    :step="step"
    :format-options="{ maximumFractionDigits: 1 }"
  >
    <slot />
  </FieldEditor.Number>
</template>
