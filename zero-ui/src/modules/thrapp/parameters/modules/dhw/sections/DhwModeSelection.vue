<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { getField } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "../../../components/module-parameters";
import * as ParameterItems from "../../../components/module-parameters/items";
import { injectDhwShownMode, useDhwModeNotes } from "../dhw-mode";

const t = tScoped("thrapp.parameters.dhw");
const { sequentialOnly } = useDhwModeNotes();
const shownOnDemand = injectDhwShownMode();
</script>

<template>
  <Parameters.Card>
    <Parameters.CardTitle>{{ t("modeSelection.title") }}</Parameters.CardTitle>
    <Parameters.Description>{{ t("modeSelection.description") }}</Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Choice
        :source="getField(ParametersType.Enabled, 'dhw', 'heatpumpOnDemandEnabled')"
        :off-label="t('modes.sequential')"
        :on-label="t('modes.heatpumpOnDemand')"
        @shown="shownOnDemand = $event"
      >
        {{ t("items.mode") }}
      </ParameterItems.Choice>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'minimumTankTemperature')"
      >
        {{ t("items.minimumTankTemperature") }}
      </ParameterItems.Temperature>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'maximumTankTemperature')"
      >
        {{ t("items.maximumTankTemperature") }}
      </ParameterItems.Temperature>
      <ParameterItems.Dutypoint
        :source="getField(ParametersType.Dutypoint, 'dhw', 'minimumPumpDutypoint')"
      >
        {{ t("items.minimumPumpDutypoint") }}
      </ParameterItems.Dutypoint>
    </Parameters.List>
    <Parameters.Group
      :title="t('modes.sequential')"
      :unused-note="sequentialOnly"
    >
      <ParameterItems.Enabled
        :source="getField(ParametersType.Enabled, 'dhw', 'heatpumpBoostingEnabled')"
      >
        {{ t("items.heatpumpBoosting") }}
      </ParameterItems.Enabled>
      <ParameterItems.Enabled
        :source="getField(ParametersType.Enabled, 'dhw', 'htBoostingEnabled')"
      >
        {{ t("items.highTemperatureBoosting") }}
      </ParameterItems.Enabled>
      <ParameterItems.Power :source="getField(ParametersType.Power, 'dhw', 'boostingMinimumHeat')">
        {{ t("items.boostingMinimumHeat") }}
      </ParameterItems.Power>
      <ParameterItems.Duration
        :source="getField(ParametersType.Duration, 'dhw', 'boostingStallWindow')"
      >
        {{ t("items.boostingStallWindow") }}
      </ParameterItems.Duration>
      <ParameterItems.Duration
        :source="getField(ParametersType.Duration, 'dhw', 'boostingStallLockout')"
      >
        {{ t("items.boostingStallLockout") }}
      </ParameterItems.Duration>
    </Parameters.Group>
  </Parameters.Card>
</template>
