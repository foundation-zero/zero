<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { provideRegion } from "../../lib/conning.utils";

/** A group inside a large card, such as Batteries or Power, named by its title. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const titleId = provideRegion();
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="cn('flex flex-col gap-2', props.class)"
  >
    <slot />
  </section>
</template>
