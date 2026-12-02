<script setup lang="ts">
import { computed, toRef } from "vue";
import { FieldRenderer, FieldRendererProps } from ".";
import { getFieldValue } from "../providers";
import { useTranslations } from "../tooltips";

/** A bearing relative to the bow, such as "10° P": negative is to port, positive to starboard. */
const props = defineProps<FieldRendererProps<number>>();

const value = getFieldValue(toRef(props, "value"));

const { units } = useTranslations();
const side = computed(() => {
  if (!value.value) return undefined;
  return value.value < 0 ? units("port") : units("starboard");
});
</script>

<template>
  <span :class="['inline-flex items-center gap-1', props.class]">
    <FieldRenderer.Degree
      :value="value"
      :transform="Math.abs"
    />
    <span v-if="side">{{ side }}</span>
  </span>
</template>
