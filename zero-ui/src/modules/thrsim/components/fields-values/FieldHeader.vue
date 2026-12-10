<script lang="ts" setup>
import { inject } from "vue";
const field = inject<string>("field")!;
</script>

<template>
  <header
    class="col-span-full border-b border-dashed border-border-subtle pb-3 text-2xl font-semibold text-muted-foreground capitalize"
  >
    {{ field }}
  </header>
</template>
