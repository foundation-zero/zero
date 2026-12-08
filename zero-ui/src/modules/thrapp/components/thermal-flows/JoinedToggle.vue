<script setup lang="ts" generic="T extends string">
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

/** Joined buttons for one choice, as the "Numeric / gauges toggle" in the app screens. */
defineProps<{ options: { value: T; label: string }[]; label: string }>();

const model = defineModel<T>({ required: true });

// A single toggle group can be cleared by clicking the active item; keep the last choice.
const select = (value: unknown) => {
  if (value) {
    model.value = value as T;
  }
};
</script>

<template>
  <ToggleGroup
    type="single"
    variant="outline"
    size="sm"
    :aria-label="label"
    :model-value="model"
    @update:model-value="select"
  >
    <ToggleGroupItem
      v-for="option in options"
      :key="option.value"
      :value="option.value"
      class="flex-none px-3"
    >
      {{ option.label }}
    </ToggleGroupItem>
  </ToggleGroup>
</template>
