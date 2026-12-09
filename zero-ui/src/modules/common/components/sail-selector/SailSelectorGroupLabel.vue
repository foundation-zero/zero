<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SAIL_SELECTOR_GROUP_LABEL_VARIANTS } from "./sail-selector.consts";
import { injectSailSelectorContext } from "./sail-selector.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const { variant } = injectSailSelectorContext();
</script>

<template>
  <h6 :class="cn(SAIL_SELECTOR_GROUP_LABEL_VARIANTS[variant], props.class)">
    <slot />
  </h6>
</template>
