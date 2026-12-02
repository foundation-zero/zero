<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

/** The colour a legend item stands for; set it with a background class. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    aria-hidden="true"
    :class="cn('size-1 shrink-0 rounded-[1px]', props.class)"
  />
</template>
