<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { injectRegionTitleId } from "../../lib/conning.utils";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const id = injectRegionTitleId();
</script>

<template>
  <h4
    :id="id"
    :class="cn('font-ui! text-muted-foreground text-base leading-8 font-normal', props.class)"
  >
    <slot />
  </h4>
</template>
