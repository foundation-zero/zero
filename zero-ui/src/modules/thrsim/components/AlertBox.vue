<script setup lang="ts">
import { RiAlertLine } from "@remixicon/vue";
</script>

<template>
  <div
    class="flex items-center gap-4 rounded-md border border-border-subtle p-4 text-muted-foreground lg:gap-6 lg:p-6"
  >
    <RiAlertLine
      stroke-width="2"
      class="text-warning"
    />
    <slot />
  </div>
</template>
