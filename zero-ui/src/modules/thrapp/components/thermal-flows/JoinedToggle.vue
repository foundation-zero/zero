<script setup lang="ts" generic="T extends string">
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";

/** One choice from a few, as a track with the active option filled solid, so it reads at a glance. */
defineProps<{ options: { value: T; label: string }[]; label: string }>();

const model = defineModel<T>({ required: true });

const ITEM_CLASS =
  "h-7 flex-1 rounded-md px-3 text-muted-foreground first:rounded-md last:rounded-md hover:bg-transparent hover:text-foreground data-[state=on]:bg-foreground data-[state=on]:text-inverse-foreground sm:flex-none";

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
    size="sm"
    class="gap-0.5 rounded-lg border border-border-subtle bg-muted p-0.5"
    :aria-label="label"
    :model-value="model"
    @update:model-value="select"
  >
    <ToggleGroupItem
      v-for="option in options"
      :key="option.value"
      :value="option.value"
      :class="ITEM_CLASS"
    >
      {{ option.label }}
    </ToggleGroupItem>
    <!-- More items with the same look, such as one that opens a popover. -->
    <slot
      name="after"
      :item-class="ITEM_CLASS"
    />
  </ToggleGroup>
</template>
