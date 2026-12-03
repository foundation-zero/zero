<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A bank's number, as on the single line: 41–46. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <h4 :class="cn('font-ui! text-foreground text-base leading-8 font-semibold', props.class)">
    <slot />
  </h4>
</template>
