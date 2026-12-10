<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <caption
    data-slot="table-caption"
    :class="cn('mt-4 text-sm text-muted-foreground', props.class)"
  >
    <slot />
  </caption>
</template>
