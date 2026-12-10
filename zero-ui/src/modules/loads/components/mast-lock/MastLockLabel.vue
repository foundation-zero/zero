<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <div
    data-slot="mast-lock-label"
    :class="
      cn(
        'max-w-full overflow-hidden text-base font-medium text-ellipsis whitespace-nowrap text-disabled-foreground transition-colors duration-250',
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
