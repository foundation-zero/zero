<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** A titled group inside a panel, with room on the right of the title for a status. */
const props = defineProps<{ title: string; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <section
    :aria-label="props.title"
    :class="cn('flex flex-col gap-2', props.class)"
  >
    <div class="flex items-center justify-between">
      <h3 class="font-ui! text-base leading-8 font-bold">{{ props.title }}</h3>
      <slot name="status" />
    </div>
    <slot />
  </section>
</template>
