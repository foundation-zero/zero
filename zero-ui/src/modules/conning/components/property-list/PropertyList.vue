<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <dl :class="cn('flex flex-col gap-0.5', props.class)">
    <slot />
  </dl>
</template>
