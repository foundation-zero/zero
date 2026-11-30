<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dt :class="cn('text-muted-foreground whitespace-nowrap', props.class)">
    <slot />
  </dt>
</template>
