<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SURFACE_CLASS } from "../../lib/conning.consts";
import { provideRegion } from "../../lib/conning.utils";

/** A small card of the Conning display, such as Speed or Thruster FWD, named by its title. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const titleId = provideRegion();
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="
      cn(
        SURFACE_CLASS,
        'border-border flex flex-col gap-2 rounded-md border p-2 backdrop-blur-[2px]',
        props.class,
      )
    "
  >
    <slot />
  </section>
</template>
