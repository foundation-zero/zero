<script setup lang="ts">
import { ZeroBanner } from "@/modules/common/components/navigation";
</script>

<template>
  <div class="flex h-svh flex-col">
    <header class="shrink-0">
      <ZeroBanner />
    </header>
    <main class="flex min-h-0 flex-1 flex-col overflow-auto">
      <Suspense>
        <slot />
      </Suspense>
    </main>
  </div>
</template>
