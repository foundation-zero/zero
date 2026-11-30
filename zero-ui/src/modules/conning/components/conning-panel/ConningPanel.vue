<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { Component, HTMLAttributes } from "vue";
import { SURFACE_CLASS } from "../../lib/conning.consts";

/** A full-height panel of the Conning display, such as Energy or Sailing. */
const props = defineProps<{ title: string; icon: Component; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <section
    :aria-label="props.title"
    :class="
      cn(
        SURFACE_CLASS,
        'border-border flex flex-col gap-8 overflow-hidden rounded-2xl border p-6 backdrop-blur-[24px]',
        props.class,
      )
    "
  >
    <h2 class="flex items-center gap-1 text-xl leading-6 font-semibold">
      <component
        :is="props.icon"
        class="size-6 shrink-0"
      />
      {{ props.title }}
    </h2>
    <slot />
  </section>
</template>
