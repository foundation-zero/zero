<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A colour's swatch and what it stands for. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <li :class="cn('flex items-center gap-2', props.class)">
    <slot />
  </li>
</template>
