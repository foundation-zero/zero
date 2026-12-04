<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <span :class="cn('flex items-center gap-1 text-2xs font-bold text-foreground', props.class)">
    <slot />
  </span>
</template>
