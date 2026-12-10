<script setup lang="ts">
import { omit } from "lodash";
import { computed } from "vue";
import { FieldEditor, NumberEditorProps } from ".";
import { getFieldValue } from "../providers";

// A delta is a temperature difference in K, which Intl has no unit for: the unit is shown beside the field.
const props = withDefaults(defineProps<NumberEditorProps & { delta?: boolean }>(), {});
const value = getFieldValue<number>();
const numberProps = computed(() => omit(props, "delta"));
</script>

<template>
  <FieldEditor.Number
    v-bind="numberProps"
    v-model="value"
    :min="0"
    :max="100"
    :step="1"
    :format-options="
      props.delta ? { maximumFractionDigits: 1 } : { unit: 'celsius', style: 'unit' }
    "
  >
    <slot />
  </FieldEditor.Number>
</template>
