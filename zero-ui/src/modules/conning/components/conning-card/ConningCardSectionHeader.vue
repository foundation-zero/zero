<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The title of a section with, on the right, what goes with it (such as a status). */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('flex items-center justify-between', props.class)">
    <slot />
  </div>
</template>
