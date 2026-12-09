<script setup lang="ts">
import { FieldEditor, injectEditorRange, NumberEditorProps } from ".";
import { getFieldValue } from "../providers";

const props = withDefaults(defineProps<NumberEditorProps>(), {});
const value = getFieldValue<number>();
const step = 100;
const range = injectEditorRange(step);
</script>

<template>
  <FieldEditor.Number
    v-bind="props"
    v-model="value"
    :min="range.min"
    :max="range.max"
    :step="step"
  >
    <slot />
  </FieldEditor.Number>
</template>
