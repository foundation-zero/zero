<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { getField } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "../../../components/module-parameters";
import * as ParameterItems from "../../../components/module-parameters/items";
import { useDhwModeNotes } from "../dhw-mode";

const t = tScoped("thrapp.parameters.dhw");
const { sequentialOnly } = useDhwModeNotes();
</script>

<template>
  <Parameters.Card>
    <Parameters.CardTitle>{{ t("boostingHighTemperature.title") }}</Parameters.CardTitle>
    <Parameters.Description>
      {{ t("boostingHighTemperature.description") }}
    </Parameters.Description>
    <Parameters.Separator />
    <Parameters.Group :unused-note="sequentialOnly">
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
      <ParameterItems.Duration
        :source="getField(ParametersType.Duration, 'dhw', 'boostingStartupGrace')"
      >
        {{ t("items.boostingStartupGrace") }}
      </ParameterItems.Duration>
    </Parameters.Group>
  </Parameters.Card>
</template>
