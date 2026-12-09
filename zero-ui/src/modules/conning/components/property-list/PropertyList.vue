<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { toRef, type HTMLAttributes } from "vue";
import { PROPERTY_LIST_VARIANTS } from "./property-list.consts";
import type { PropertyListSize, PropertyListVariant } from "./property-list.types";
import { providePropertyListContext } from "./property-list.utils";

/** Lines of labels and their values, as a description list. */
const props = withDefaults(
  defineProps<{
    variant?: PropertyListVariant;
    size?: PropertyListSize;
    class?: HTMLAttributes["class"];
  }>(),
  { variant: "outlined", size: "default", class: undefined },
);

providePropertyListContext({ variant: toRef(props, "variant"), size: toRef(props, "size") });
</script>

<template>
  <dl :class="cn('flex flex-col', PROPERTY_LIST_VARIANTS[props.variant], props.class)">
    <slot />
  </dl>
</template>
