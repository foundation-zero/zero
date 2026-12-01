<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{ text?: string }>();

// The title is upper case, and the upper case of µ is Μ, which reads as an M: µGrid stays µGRID.
const parts = computed(() => (props.text ?? "").split(/(µ)/));
</script>

<template>
  <span>
    <template
      v-for="(part, index) in parts"
      :key="index"
    >
      <span
        v-if="part === 'µ'"
        class="normal-case"
        >µ</span
      >
      <template v-else>{{ part }}</template>
    </template>
  </span>
</template>
