<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The value of a property line, on its right. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dd :class="cn('text-foreground flex flex-1 justify-end whitespace-nowrap', props.class)">
    <slot />
  </dd>
</template>
