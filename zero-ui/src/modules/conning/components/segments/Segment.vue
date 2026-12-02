<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** One state in a row of segments; `active` lights it. Display only. */
const props = defineProps<{ active: boolean; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :data-state="props.active ? 'on' : 'off'"
    :aria-current="props.active || undefined"
    :class="
      cn(
        'border-border-subtle bg-disabled text-disabled-foreground flex-1 rounded-lg border px-2 py-[7px] text-center text-base leading-3 font-medium',
        'data-[state=on]:bg-constructive data-[state=on]:text-inverse-foreground',
        props.class,
      )
    "
  >
    <slot />
  </span>
</template>
