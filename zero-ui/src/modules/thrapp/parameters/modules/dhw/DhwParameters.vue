<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { provideHideEditorIfNotEditable } from "@/modules/thrapp/mimics/providers/forms.ts";
import * as Parameters from "../../components/module-parameters";
import { provideDhwShownMode } from "./dhw-mode";
import DhwBoostingHighTemperature from "./sections/DhwBoostingHighTemperature.vue";
import DhwFillingParameters from "./sections/DhwFillingParameters.vue";
import DhwHeatpump from "./sections/DhwHeatpump.vue";
import DhwModeSelection from "./sections/DhwModeSelection.vue";
import DhwPidTuning from "./sections/DhwPidTuning.vue";
import DhwTankSelection from "./sections/DhwTankSelection.vue";

const t = tScoped("thrapp.parameters");

provideHideEditorIfNotEditable(false);
provideDhwShownMode();
</script>

<template>
  <Parameters.Root>
    <Parameters.Header>
      {{ t("dhw.title") }}
      <Parameters.ResetButton module="dhw" />
    </Parameters.Header>
    <DhwTankSelection />
    <DhwFillingParameters />
    <DhwModeSelection />
    <DhwHeatpump />
    <DhwBoostingHighTemperature />
  </Parameters.Root>

  <Parameters.Pid class="mt-6">
    <Parameters.Header>
      {{ t("pid.title") }}
    </Parameters.Header>
    <DhwPidTuning />
  </Parameters.Pid>
</template>
