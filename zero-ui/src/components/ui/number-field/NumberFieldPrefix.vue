<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <span
    data-slot="prefix"
    :class="
      cn(
        'absolute top-0.5 bottom-0.5 left-0.5 flex transform items-center rounded-l-sm border-r border-border-subtle bg-muted px-3 font-mono text-muted-foreground',
        props.class,
      )
    "
  >
    <slot />
  </span>
</template>
