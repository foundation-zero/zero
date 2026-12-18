<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { HTMLAttributes } from "vue";

const props = defineProps<{ class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    data-slot="target-box-line"
    :class="cn('h-2.75 w-px bg-constructive', props.class)"
  />
</template>
