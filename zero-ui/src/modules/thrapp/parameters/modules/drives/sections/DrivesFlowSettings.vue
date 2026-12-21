<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { getField } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "../../../components/module-parameters";
import * as ParameterItems from "../../../components/module-parameters/items";

const t = tScoped("thrapp.parameters.drives");
</script>

<template>
  <Parameters.Card>
    <Parameters.CardTitle>{{ t("flowSettings.title") }}</Parameters.CardTitle>
    <Parameters.Description>{{ t("flowSettings.description") }}</Parameters.Description>
    <Parameters.Separator />
    <Parameters.List>
      <ParameterItems.Flow
        :source="getField(ParametersType.Flow, 'drives', 'shorepowerFlowSetpoint')"
      >
        {{ t("items.shorepowerFlowSetpoint") }}
      </ParameterItems.Flow>
      <ParameterItems.Flow
        :source="getField(ParametersType.Flow, 'drives', 'shorepowerMinimumFlow')"
      >
        {{ t("items.shorepowerMinimumFlow") }}
      </ParameterItems.Flow>
      <ParameterItems.Dutypoint
        :source="getField(ParametersType.Dutypoint, 'drives', 'shorepowerMinimumPumpDutypoint')"
      >
        {{ t("items.shorepowerMinimumPumpDutypoint") }}
      </ParameterItems.Dutypoint>
      <ParameterItems.Dutypoint
        :source="getField(ParametersType.Dutypoint, 'drives', 'drivesMinimumPumpDutypoint')"
      >
        {{ t("items.drivesMinimumPumpDutypoint") }}
      </ParameterItems.Dutypoint>
      <ParameterItems.Flow
        :source="getField(ParametersType.Flow, 'drives', 'propulsionDrivesFlowSetpoint')"
      >
        {{ t("items.propulsionDrivesFlowSetpoint") }}
      </ParameterItems.Flow>
      <ParameterItems.FlowControl
        :source="getField(ParametersType.FlowControl, 'drives', 'flowcontrolMinimumOpening')"
      >
        {{ t("items.flowcontrolMinimumOpening") }}
      </ParameterItems.FlowControl>
    </Parameters.List>
  </Parameters.Card>
</template>
