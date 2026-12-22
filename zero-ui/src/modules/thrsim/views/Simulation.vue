<script setup lang="ts">
import { toRefs } from "vue";
import { useI18n } from "vue-i18n";
import AlertBox from "../components/AlertBox.vue";
import SimulationControls from "../components/SimulationControls.vue";
import { useSimulationStore } from "../stores/simulation.ts";

const { t } = useI18n();
const { status } = toRefs(useSimulationStore());
</script>
<template>
  <template v-if="status">
    <header class="mb-4 text-3xl">
      {{ t("thrs.views.simulation.inputs") }}
    </header>

    <SimulationControls />
  </template>

  <AlertBox v-else>
    {{ t("thrs.views.simulation.noActive") }}
  </AlertBox>
</template>
