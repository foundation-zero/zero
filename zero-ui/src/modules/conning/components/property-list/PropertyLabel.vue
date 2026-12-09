<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { PROPERTY_LABEL_VARIANTS } from "./property-list.consts";
import { injectPropertyListContext } from "./property-list.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant } = injectPropertyListContext();
</script>

<template>
  <dt :class="cn('whitespace-nowrap', PROPERTY_LABEL_VARIANTS[variant], props.class)">
    <slot />
  </dt>
</template>
