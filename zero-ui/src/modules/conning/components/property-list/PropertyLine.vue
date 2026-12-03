<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { PROPERTY_LINE_SIZES, PROPERTY_LINE_VARIANTS } from "./property-list.consts";
import { injectPropertyListContext } from "./property-list.utils";

/** A label and its value on one line. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant, size } = injectPropertyListContext();
</script>

<template>
  <div
    :class="
      cn(
        'flex items-center gap-6',
        PROPERTY_LINE_VARIANTS[variant],
        PROPERTY_LINE_SIZES[size],
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
