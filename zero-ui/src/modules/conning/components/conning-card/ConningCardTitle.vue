<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { injectRegionTitleId } from "../../lib/conning.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const id = injectRegionTitleId();
</script>

<template>
  <h3
    :id="id"
    :class="
      cn('font-ui! text-muted-foreground text-center text-sm leading-3.5 font-bold', props.class)
    "
  >
    <slot />
  </h3>
</template>
