<script setup lang="ts">
/** The labels under a level bar: its minimum, its maximum and optionally a mark in between. */
const props = defineProps<{ min: string; max: string; mark?: string; markAt?: number }>();
</script>

<template>
  <div class="text-disabled-foreground flex text-[10px] leading-2.5">
    <span
      class="shrink-0"
      :class="{ grow: props.mark === undefined }"
      :style="props.mark === undefined ? undefined : { width: `${(props.markAt ?? 0) * 100}%` }"
    >
      {{ props.min }}
    </span>
    <span
      v-if="props.mark !== undefined"
      class="grow"
    >
      {{ props.mark }}
    </span>
    <span class="shrink-0 text-right">{{ props.max }}</span>
  </div>
</template>
