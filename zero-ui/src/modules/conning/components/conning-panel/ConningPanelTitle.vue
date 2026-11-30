<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { injectRegionTitleId } from "../../lib/conning.utils";

/** The title of a panel; an icon in it gets the designed size. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const id = injectRegionTitleId();
</script>

<template>
  <h2
    :id="id"
    :class="
      cn(
        'flex items-center gap-1 text-xl leading-6 font-semibold [&>svg]:size-6 [&>svg]:shrink-0',
        props.class,
      )
    "
  >
    <slot />
  </h2>
</template>
