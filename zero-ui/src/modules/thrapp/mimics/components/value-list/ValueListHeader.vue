<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <li
    :class="
      cn('flex items-center gap-1 border-border-subtle text-2xs text-muted-foreground', props.class)
    "
  >
    <slot />
  </li>
</template>
