<script setup lang="ts">
import { createSizeAndViewbox } from "..";

defineProps<{ width: number; height: number }>();
</script>

<template>
  <svg v-bind="createSizeAndViewbox(width, height)">
    <foreignObject
      width="100%"
      height="100%"
    >
      <div
        class="flex-col rounded-md border border-dashed border-flows-pipe bg-muted-foreground/5 p-1 text-center text-2xs text-muted-foreground"
        :style="{
          height: `${height}px`,
          width: `${width}px`,
        }"
      >
        <slot />
      </div>
    </foreignObject>
  </svg>
</template>
