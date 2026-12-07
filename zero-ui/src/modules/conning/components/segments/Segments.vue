<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A row of states side by side, with the current one lit, such as the station in command. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div :class="cn('flex gap-0.5', props.class)">
    <slot />
  </div>
</template>
