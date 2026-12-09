<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { provideRegion } from "../../lib/conning.utils";

/** An outlined part of a section, such as Solar under Power, named by its title. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const titleId = provideRegion();
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="cn('flex flex-col rounded-md border border-border-subtle px-2 py-0.75', props.class)"
  >
    <slot />
  </section>
</template>
