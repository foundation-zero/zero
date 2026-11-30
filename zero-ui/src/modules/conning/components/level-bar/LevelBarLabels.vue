<script setup lang="ts">
import type { LevelBarMark } from "./level-bar.types";

/** The labels under a level bar: its minimum, its maximum and optionally a mark in between. */
const props = defineProps<{ min: string; max: string; mark?: LevelBarMark }>();
</script>

<template>
  <div class="text-disabled-foreground flex text-[10px] leading-2.5">
    <span
      class="shrink-0"
      :class="{ grow: !props.mark }"
      :style="props.mark && { width: `${props.mark.at * 100}%` }"
    >
      {{ props.min }}
    </span>
    <span
      v-if="props.mark"
      class="grow"
    >
      {{ props.mark.label }}
    </span>
    <span class="shrink-0 text-right">{{ props.max }}</span>
  </div>
</template>
