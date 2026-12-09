<script setup lang="ts">
import Toggle from "@/components/ui/toggle/Toggle.vue";
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SAIL_SELECTOR_ITEM_VARIANTS } from "./sail-selector.consts";
import { injectSailSelectorContext } from "./sail-selector.utils";

/** A sail: a toggle to pick it, or, `readonly`, a chip that shows whether it is set. */
const props = defineProps<{ readonly?: boolean; class?: HTMLAttributes["class"] }>();
const modelValue = defineModel<boolean>({ required: true });

const { variant } = injectSailSelectorContext();
</script>

<template>
  <span
    v-if="props.readonly"
    :data-state="modelValue ? 'on' : 'off'"
    :aria-current="modelValue || undefined"
    :class="cn(SAIL_SELECTOR_ITEM_VARIANTS[variant], props.class)"
  >
    <slot />
  </span>
  <Toggle
    v-else
    v-model="modelValue"
    variant="outline"
    :class="cn(SAIL_SELECTOR_ITEM_VARIANTS[variant], props.class)"
  >
    <slot />
  </Toggle>
</template>
