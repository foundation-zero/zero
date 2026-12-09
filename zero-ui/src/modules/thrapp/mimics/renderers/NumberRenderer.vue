<script setup lang="ts">
import AnimatedNumber from "@/modules/common/components/animated-number/AnimatedNumber.vue";
import { cn, formatNumber, isDefined } from "@/modules/common/lib/utils";
import { computed } from "vue";
import { FieldRendererProps } from ".";
import { getFieldValue } from "../providers";

const props = defineProps<
  FieldRendererProps<number> & {
    unit?: string | ((absRawValue: number, absTransformedValue: number) => string);
    dense?: boolean;
    transform?: (value: number) => number;
  }
>();

const fieldValue = getFieldValue<number>();
const rawValue = computed(() => (props.value !== undefined ? props.value : fieldValue.value));
const transformedValue = computed(() => {
  return props.transform && isDefined(rawValue.value)
    ? props.transform(rawValue.value)
    : rawValue.value;
});

const format = computed(() =>
  props.formatOptions ? formatNumber(0, props.formatOptions) : props.format,
);

const unit = computed(() => {
  if (typeof props.unit === "function") {
    return isDefined(transformedValue.value) && isDefined(rawValue.value)
      ? props.unit(Math.abs(rawValue.value), Math.abs(transformedValue.value))
      : undefined;
  } else {
    return props.unit;
  }
});
</script>

<template>
  <span
    data-slot="field-value"
    :class="cn('inline-flex items-center', { 'gap-0.5': !dense }, props.class)"
  >
    <AnimatedNumber
      :to="transformedValue"
      :format="format"
    />
    <span v-if="unit">{{ unit }}</span>
  </span>
</template>
