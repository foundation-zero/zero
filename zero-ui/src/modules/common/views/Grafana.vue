<script setup lang="ts">
import { Button } from "@/components/ui/button";
import { TopNav } from "@/modules/common/components/navigation";
import { grafanaUrl as toGrafanaUrl } from "@/modules/common/lib/grafana";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";

const { t } = useI18n();
const route = useRoute();
const grafanaUrl = computed(() => toGrafanaUrl(route.params.dashboard as string | undefined));
</script>

<template>
  <TopNav />

  <main class="h-svh bg-background pt-20 md:pt-24">
    <iframe
      v-if="grafanaUrl"
      :src="grafanaUrl"
      class="h-full w-full border-0"
      :title="t('apps.grafana')"
      loading="lazy"
      referrerpolicy="strict-origin-when-cross-origin"
    />

    <section
      v-else
      class="flex h-full items-center justify-center px-6"
    >
      <div class="max-w-xl rounded-xl border border-border bg-card p-8 text-center">
        <h1 class="text-xl font-semibold text-foreground">
          {{ t("views.grafana.notConfigured") }}
        </h1>
        <p class="mt-3 text-muted-foreground">
          {{ t("views.grafana.configureEnv") }}
        </p>
        <RouterLink
          class="mt-5 inline-block"
          :to="{ name: 'splash' }"
        >
          <Button variant="secondary">{{ t("views.grafana.backToSplash") }}</Button>
        </RouterLink>
      </div>
    </section>
  </main>
</template>
