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
    <Parameters.CardTitle>{{ t("boostingHighTemperature.title") }}</Parameters.CardTitle>
    <Parameters.Description>
      {{ t("boostingHighTemperature.description") }}
    </Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Enabled
        :source="getField(ParametersType.Enabled, 'dhw', 'htBoostingEnabled')"
      >
        {{ t("items.highTemperatureBoosting") }}
      </ParameterItems.Enabled>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'htBoostingStart')"
      >
        {{ t("items.htBoostingStart") }}
      </ParameterItems.Temperature>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'htBoostingTarget')"
      >
        {{ t("items.htBoostingTarget") }}
      </ParameterItems.Temperature>
      <ParameterItems.Flow :source="getField(ParametersType.Flow, 'dhw', 'htBoostingFlowSetpoint')">
        {{ t("items.boostingFlow") }}
      </ParameterItems.Flow>
      <ParameterItems.TemperatureDifference
        :source="getField(ParametersType.dT, 'dhw', 'htBoostingMinimumDelta')"
      >
        {{ t("items.htBoostingMinimumDelta") }}
      </ParameterItems.TemperatureDifference>
    </Parameters.List>
  </Parameters.Card>
</template>
