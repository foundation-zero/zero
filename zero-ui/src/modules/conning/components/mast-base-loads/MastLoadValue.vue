<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dd :class="cn('text-foreground text-base leading-4 font-semibold', props.class)">
    <slot />
  </dd>
</template>
