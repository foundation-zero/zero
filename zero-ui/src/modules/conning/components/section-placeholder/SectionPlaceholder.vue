<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** Marks where a part of the Conning display comes, until it is built. */
const props = defineProps<{ title: string; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <section
    :aria-label="props.title"
    :class="
      cn(
        'border-border-subtle text-muted-foreground flex items-center justify-center rounded-xl border border-dashed text-sm',
        props.class,
      )
    "
  >
    {{ props.title }}
  </section>
</template>
