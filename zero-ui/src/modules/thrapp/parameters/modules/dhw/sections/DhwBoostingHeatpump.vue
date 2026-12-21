<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { getField } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "../../../components/module-parameters";
import * as ParameterItems from "../../../components/module-parameters/items";

const t = tScoped("thrapp.parameters.dhw");
</script>

<template>
  <Parameters.Card>
    <Parameters.CardTitle>{{ t("boostingHeatpump.title") }}</Parameters.CardTitle>
    <Parameters.Description>{{ t("boostingHeatpump.description") }}</Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Enabled
        :source="getField(ParametersType.Enabled, 'dhw', 'heatpumpBoostingEnabled')"
      >
        {{ t("items.heatpumpBoosting") }}
      </ParameterItems.Enabled>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'heatpumpBoostingStart')"
      >
        {{ t("items.heatpumpBoostingStart") }}
      </ParameterItems.Temperature>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'heatpumpBoostingTarget')"
      >
        {{ t("items.heatpumpBoostingTarget") }}
      </ParameterItems.Temperature>
      <ParameterItems.Flow :source="getField(ParametersType.Flow, 'dhw', 'heatpumpFlowSetpoint')">
        {{ t("items.heatpumpFlow") }}
      </ParameterItems.Flow>
      <ParameterItems.Flow :source="getField(ParametersType.Flow, 'dhw', 'heatpumpMinimumFlow')">
        {{ t("items.heatpumpMinimumFlow") }}
      </ParameterItems.Flow>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'heatpumpTemperatureSetpoint')"
      >
        {{ t("items.heatpumpTemperature") }}
      </ParameterItems.Temperature>
      <ParameterItems.Duration
        :source="getField(ParametersType.Duration, 'dhw', 'heatpumpStartupGrace')"
      >
        {{ t("items.heatpumpStartupGrace") }}
      </ParameterItems.Duration>
      <ParameterItems.Duration
        :source="getField(ParametersType.Duration, 'dhw', 'heatpumpStoppingTimeout')"
      >
        {{ t("items.heatpumpStoppingTimeout") }}
      </ParameterItems.Duration>
    </Parameters.List>
  </Parameters.Card>
</template>
