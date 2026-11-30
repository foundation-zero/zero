<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A label and its value on one outlined line; the default slot holds the value. */
const props = defineProps<{ label: string; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="
      cn(
        'border-border-subtle flex items-center gap-6 rounded-lg border py-0.5 pr-0.5 pl-2 text-xs leading-3',
        props.class,
      )
    "
  >
    <dt class="text-muted-foreground whitespace-nowrap">{{ props.label }}</dt>
    <dd class="text-foreground flex flex-1 justify-end whitespace-nowrap">
      <slot />
    </dd>
  </div>
</template>
