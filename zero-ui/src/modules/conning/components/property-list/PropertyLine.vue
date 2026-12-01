<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { PROPERTY_LINE_VARIANTS } from "./property-list.consts";
import { injectPropertyListContext } from "./property-list.utils";

/** A label and its value on one line. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant } = injectPropertyListContext();
</script>

<template>
  <div
    :class="
      cn('flex items-center gap-6 text-xs leading-3', PROPERTY_LINE_VARIANTS[variant], props.class)
    "
  >
    <slot />
  </div>
</template>
