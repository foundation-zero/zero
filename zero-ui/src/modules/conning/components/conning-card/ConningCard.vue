<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SURFACE_CLASS } from "../../lib/conning.consts";

/** A small card of the Conning display, such as Speed or Thruster FWD. */
const props = defineProps<{ title: string; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <section
    :aria-label="props.title"
    :class="
      cn(
        SURFACE_CLASS,
        'border-border flex flex-col gap-2 rounded-md border p-2 backdrop-blur-[2px]',
        props.class,
      )
    "
  >
    <h3 class="font-ui! text-muted-foreground text-center text-sm leading-3.5 font-bold">
      {{ props.title }}
    </h3>
    <slot />
  </section>
</template>
