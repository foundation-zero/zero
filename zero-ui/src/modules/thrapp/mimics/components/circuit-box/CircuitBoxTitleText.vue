<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ text?: string }>();

// The title is upper case, so these keep their own case: µ, whose upper case Μ reads as an M
// (µGrid stays µGRID), and the plural s of an abbreviation (ESIs stays ESIs, not ESIS).
const KEEP_CASE = /(µ|(?<=[A-Z]{2})s\b)/;
const parts = computed(() => (props.text ?? "").split(KEEP_CASE));
</script>

<template>
  <span>
    <template
      v-for="(part, index) in parts"
      :key="index"
    >
      <span
        v-if="index % 2 === 1"
        class="normal-case"
        >{{ part }}</span
      >
      <template v-else>{{ part }}</template>
    </template>
  </span>
</template>
