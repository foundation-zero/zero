<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The mode a system runs in, such as a thruster's PCS mode, highlighted in a rounded chip. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :class="
      cn(
        'border-border-subtle bg-background text-attention flex h-4 items-center justify-center rounded-full border px-2 text-[10px] leading-2.5 whitespace-nowrap',
        props.class,
      )
    "
  >
    <slot />
  </span>
</template>
