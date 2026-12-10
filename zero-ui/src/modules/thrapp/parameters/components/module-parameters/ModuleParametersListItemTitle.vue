<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <h5 :class="cn('flex items-center gap-2 font-ui! font-medium text-foreground', props.class)">
    <slot />
  </h5>
</template>
