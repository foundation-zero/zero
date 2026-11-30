<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { SURFACE_CLASS } from "../../lib/conning.consts";
import { provideRegion } from "../../lib/conning.utils";

/** A full-height panel of the Conning display, such as Energy or Sailing, named by its title. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const titleId = provideRegion();
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="
      cn(
        SURFACE_CLASS,
        'border-border flex flex-col gap-8 overflow-hidden rounded-2xl border p-6 backdrop-blur-[24px]',
        props.class,
      )
    "
  >
    <slot />
  </section>
</template>
