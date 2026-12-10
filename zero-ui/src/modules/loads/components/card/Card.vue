<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="
      cn(
        'flex flex-col items-center justify-end rounded-xs border border-border-subtle bg-background p-2',
        props.class,
      )
    "
  >
    <slot />
  </div>
</template>
