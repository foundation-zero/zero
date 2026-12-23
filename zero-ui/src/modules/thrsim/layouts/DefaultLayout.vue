<script setup lang="ts">
import TopNav from "@/modules/common/components/navigation/TopNav.vue";
import TopNavAppLogo from "@/modules/common/components/navigation/TopNavAppLogo.vue";
import TopNavToolbar from "@/modules/common/components/navigation/TopNavToolbar.vue";
import { mqttGraphqlClient } from "@/modules/thrapp/graphql/client";
import SimulationActions from "@/modules/thrsim/components/SimulationActions.vue";
import { provideClient } from "@urql/vue";
import { onMounted, onUnmounted, toRefs } from "vue";
import { useI18n } from "vue-i18n";
import { useSimulationStore } from "../stores/simulation";

// Provide the URL client to inner scope. Pinia stores have their own scope, so they need to manually provide the correct context.
provideClient(mqttGraphqlClient);

const { t } = useI18n();

const simulationStore = useSimulationStore();
const { startPolling, stopPolling } = simulationStore;
const { activeSimulationName } = toRefs(simulationStore);

onMounted(startPolling);
onUnmounted(stopPolling);
</script>

<template>
  <main class="h-svh pt-[12em]">
    <Suspense>
      <article class="flex h-full flex-col px-4 md:px-6 md:pb-6">
        <slot />
      </article>
    </Suspense>
  </main>
  <TopNav class="z-1">
    <TopNavToolbar>
      <template #left-content>
        <TopNavAppLogo>
          {{ t("apps.thrsim") }}
        </TopNavAppLogo>
      </template>

      <template #right-content>
        <SimulationActions />
      </template>
    </TopNavToolbar>
    <TopNavToolbar
      v-if="activeSimulationName"
      class="py-1 md:py-2"
    >
      <template #left>
        <span class="flex items-center gap-2 text-base leading-none font-medium">
          <span class="text-muted-foreground">{{ t("thrs.views.simulation.title") }}</span>
          {{ activeSimulationName }}
        </span>
      </template>
    </TopNavToolbar>
  </TopNav>
</template>
