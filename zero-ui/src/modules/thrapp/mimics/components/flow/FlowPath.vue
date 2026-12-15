<script setup lang="ts">
/** A stretch of a circuit's flows, shown while the valves along it let water through. */
defineProps<{ open: boolean }>();
</script>

<template>
  <g
    class="transition-opacity duration-1000"
    :class="open ? 'opacity-100' : 'opacity-0'"
  >
    <slot />
  </g>
</template>
