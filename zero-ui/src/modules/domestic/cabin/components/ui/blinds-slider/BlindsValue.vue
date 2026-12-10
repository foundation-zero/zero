<script setup lang="ts">
import { cn, ratioAsPercentage, toInversedPercentage } from "@common/lib/utils";
import { HTMLAttributes } from "vue";
import { getContext } from ".";

defineProps<{
  class?: HTMLAttributes["class"];
}>();

const { value } = getContext();
const percentage = ratioAsPercentage(value, true);
</script>

<template>
  <span :class="cn('relative', $props.class)">
    <span
      class="font-extrabold"
      data-testid="blindsPosition"
    >
      <span>{{ toInversedPercentage(percentage) }}</span>
    </span>
    <span
      class="absolute -right-0.5 bottom-2 translate-x-full text-r3xs font-extralight text-muted-foreground"
      >&percnt;</span
    >
  </span>
</template>
