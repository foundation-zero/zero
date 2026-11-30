<script setup lang="ts">
import AnimatedNumber from "@common/components/animated-number/AnimatedNumber.vue";
import { isPlaceholder, PlaceholderValue } from "@common/components/placeholder";
import type { MeasuredValue } from "./conning-value.types";
import { formatConningValue, formatMissingValue } from "./conning-value.utils";

/** A value with its unit: "-" while it is missing, a placeholder while it has no source. */
const props = withDefaults(
  defineProps<{ value: MeasuredValue; unit?: string; fractionDigits?: number; signed?: boolean }>(),
  { unit: undefined, fractionDigits: 0, signed: false },
);
</script>

<template>
  <PlaceholderValue v-if="isPlaceholder(props.value)" />
  <AnimatedNumber
    v-else
    :to="props.value"
    :format="formatConningValue(props.fractionDigits, { signed: props.signed, unit: props.unit })"
    :fallback="formatMissingValue(props.unit)"
  />
</template>
