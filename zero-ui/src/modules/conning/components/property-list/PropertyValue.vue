<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { PROPERTY_VALUE_SIZES } from "./property-list.consts";
import { injectPropertyListContext } from "./property-list.utils";

/** The value of a property line, on its right. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { size } = injectPropertyListContext();
</script>

<template>
  <dd
    :class="
      cn(
        'flex flex-1 justify-end whitespace-nowrap text-foreground',
        PROPERTY_VALUE_SIZES[size],
        props.class,
      )
    "
  >
    <slot />
  </dd>
</template>
