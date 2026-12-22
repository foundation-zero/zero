<script setup lang="ts">
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { getFieldValue } from "@modules/thrapp/mimics/providers";
import { injectValueForm } from "@modules/thrapp/mimics/providers/forms";
import { computed, watch } from "vue";

defineProps<{ offLabel: string; onLabel: string }>();

const enabled = getFieldValue<boolean>();
const form = injectValueForm();

/** The value shown, which is the edit while it is being saved and the saved value otherwise. */
const emit = defineEmits<{ shown: [enabled: boolean | undefined] }>();
watch(enabled, (shown) => emit("shown", shown), { immediate: true });

const choice = computed(() =>
  enabled.value === undefined ? undefined : enabled.value ? "on" : "off",
);

// Clicking the selected option again clears the group's value, which is no choice to save.
// A choice made while the previous one is being saved would be dropped with it.
const choose = (chosen?: string) => {
  if (chosen && !form?.isPending.value) enabled.value = chosen === "on";
};
</script>

<template>
  <ToggleGroup
    :model-value="choice"
    type="single"
    variant="outline"
    size="sm"
    class="w-full"
    :disabled="!form?.isEditable.value"
    @update:model-value="choose"
  >
    <ToggleGroupItem
      value="off"
      class="flex-1"
    >
      {{ offLabel }}
    </ToggleGroupItem>
    <ToggleGroupItem
      value="on"
      class="flex-1"
    >
      {{ onLabel }}
    </ToggleGroupItem>
  </ToggleGroup>
</template>
