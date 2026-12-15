<script setup lang="ts">
import { ratioAsPercentage } from "@/modules/common/lib/utils";
import { FieldEditor, injectEditorRange, NumberEditorProps } from ".";
import { getFieldValue } from "../providers";

const props = withDefaults(defineProps<NumberEditorProps>(), {
  step: 1,
});

const value = getFieldValue<number>();
const percentage = ratioAsPercentage(value);
// Rounded to hundredths of a percent, so a ratio of 0.07 is 7 rather than 7.000000000000001.
const range = injectEditorRange(props.step, (ratio) => Math.round(ratio * 10_000) / 100);
</script>

<template>
  <FieldEditor.Number
    v-bind="{ ...props, ...range }"
    v-model="percentage"
    :format-options="{ unit: 'percent', style: 'unit' }"
  >
    <slot />
  </FieldEditor.Number>
</template>
