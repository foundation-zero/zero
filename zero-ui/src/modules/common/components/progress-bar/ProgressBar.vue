<script setup lang="ts">
defineProps<{ pending?: boolean; progress?: number }>();
</script>

<template>
  <div
    class="h-1 w-full overflow-hidden transition-all"
    :class="{ 'opacity-0': !pending, 'opacity-100': pending || progress }"
  >
    <div
      class="h-full bg-primary"
      :class="{ 'left-right w-full origin-[0%_50%] animate-progress': pending }"
      :style="{ width: progress !== undefined ? `${progress}%` : undefined }"
    ></div>
  </div>
</template>
