<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <header
    :class="
      cn(
        'flex max-w-full flex-nowrap items-center font-headers text-sm font-bold tracking-wider text-foreground uppercase',
        props.class,
      )
    "
  >
    <slot />
  </header>
</template>
