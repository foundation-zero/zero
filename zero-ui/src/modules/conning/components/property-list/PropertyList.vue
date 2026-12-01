<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { toRef, type HTMLAttributes } from "vue";
import { PROPERTY_LIST_VARIANTS } from "./property-list.consts";
import type { PropertyListVariant } from "./property-list.types";
import { providePropertyListContext } from "./property-list.utils";

/** Lines of labels and their values, as a description list. */
const props = withDefaults(
  defineProps<{ variant?: PropertyListVariant; class?: HTMLAttributes["class"] }>(),
  { variant: "outlined", class: undefined },
);

providePropertyListContext({ variant: toRef(props, "variant") });
</script>

<template>
  <dl :class="cn('flex flex-col', PROPERTY_LIST_VARIANTS[props.variant], props.class)">
    <slot />
  </dl>
</template>
