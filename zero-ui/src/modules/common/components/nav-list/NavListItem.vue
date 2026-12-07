<script setup lang="ts">
import { RouteLocationRaw } from "vue-router";

defineProps<{ to: RouteLocationRaw; active?: boolean; disabled?: boolean }>();
</script>

<template>
  <li
    class="rounded-md font-light transition-all duration-250 hover:bg-background"
    :class="{
      'font-medium text-brand': active,
      'text-muted-foreground': !active,
    }"
  >
    <RouterLink
      v-if="!disabled"
      :to="to"
      class="flex items-center px-3 py-2"
    >
      <slot />
    </RouterLink>
    <span
      v-else
      class="pointer-events-none flex items-center px-3 py-2 text-primary/40"
    >
      <slot />
    </span>
  </li>
</template>
