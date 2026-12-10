<script setup lang="ts">
import { AppHeader, AppHeaderLogo } from "@/modules/common/components/navigation";
import { useI18n } from "vue-i18n";

const { t } = useI18n();
</script>

<template>
  <div class="flex h-svh flex-col">
    <AppHeader>
      <template #logo>
        <AppHeaderLogo :to="{ name: 'fiberOptics' }">{{ t("apps.fiberOptics") }}</AppHeaderLogo>
      </template>
    </AppHeader>
    <main class="flex min-h-0 flex-1 flex-col overflow-y-auto p-4 md:p-6">
      <Suspense>
        <slot />
      </Suspense>
    </main>
  </div>
</template>
