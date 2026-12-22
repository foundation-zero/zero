<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { getField } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "../../../components/module-parameters";
import * as ParameterItems from "../../../components/module-parameters/items";
import { useDhwModeNotes } from "../dhw-mode";

const t = tScoped("thrapp.parameters.dhw");
const { onDemandOnly } = useDhwModeNotes();
</script>

<template>
  <Parameters.Card>
    <Parameters.CardTitle>{{ t("fillingParameters.title") }}</Parameters.CardTitle>
    <Parameters.Description>{{ t("fillingParameters.description") }}</Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Level :source="getField(ParametersType.Level, 'dhw', 'minimumTankLevel')">
        {{ t("items.minimumTankLevel") }}
      </ParameterItems.Level>
      <ParameterItems.Level :source="getField(ParametersType.Level, 'dhw', 'maximumTankLevel')">
        {{ t("items.maximumTankLevel") }}
      </ParameterItems.Level>
      <ParameterItems.Level :source="getField(ParametersType.Level, 'dhw', 'fullLevelLowerBand')">
        {{ t("items.fullTankLevel") }}
      </ParameterItems.Level>
      <ParameterItems.Temperature
        :source="getField(ParametersType.Temperature, 'dhw', 'fillingTemperatureSetpoint')"
      >
        {{ t("items.fillingTemperature") }}
      </ParameterItems.Temperature>
      <ParameterItems.FlowControl
        :source="getField(ParametersType.FlowControl, 'dhw', 'drivesFlowcontrolMinimumSetpoint')"
      >
        {{ t("items.minimumFlowDrives") }}
      </ParameterItems.FlowControl>
      <ParameterItems.FlowControl
        :source="getField(ParametersType.FlowControl, 'dhw', 'dcFlowcontrolMinimumSetpoint')"
      >
        {{ t("items.minimumFlowDC") }}
      </ParameterItems.FlowControl>
    </Parameters.List>
    <Parameters.Group
      :title="t('modes.heatpumpOnDemand')"
      :unused-note="onDemandOnly"
    >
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
    </Parameters.Group>
  </Parameters.Card>
</template>
