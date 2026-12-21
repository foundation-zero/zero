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
    <Parameters.CardTitle>{{ t("heatpumpOnDemand.title") }}</Parameters.CardTitle>
    <Parameters.Description>{{ t("heatpumpOnDemand.description") }}</Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Enabled
        :source="getField(ParametersType.Enabled, 'dhw', 'heatpumpOnDemandEnabled')"
      >
        {{ t("items.heatpumpOnDemand") }}
      </ParameterItems.Enabled>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'onDemandFillPauseTemperature')"
      >
        {{ t("items.onDemandFillPauseTemperature") }}
      </ParameterItems.Temperature>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'onDemandFillResumeTemperature')"
      >
        {{ t("items.onDemandFillResumeTemperature") }}
      </ParameterItems.Temperature>
    </Parameters.List>
  </Parameters.Card>
</template>
