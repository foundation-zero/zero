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
    :class="cn('font-ui! text-base leading-8 font-bold', props.class)"
  >
    <slot />
  </h3>
</template>
