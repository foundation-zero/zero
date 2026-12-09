<script setup lang="ts">
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import {
  LevelBar,
  LevelBarLabel,
  LevelBarLabels,
  LevelBarRow,
  LevelBarStack,
  LevelBarValues,
} from "../level-bar";
import {
  HEAT_RECOVERY_POWER_MAX,
  HEAT_RECOVERY_SOURCES,
  HEAT_STORAGE_CAPACITY,
  HEAT_STORAGE_RESERVE,
} from "./energy.consts";

const t = tScoped("conning.energy");

const toHeatLevel = (watts: number) => watts / HEAT_RECOVERY_POWER_MAX;
</script>

<template>
  <ConningCardSection>
    <ConningCardSectionTitle>{{ t("heatRecovery") }}</ConningCardSectionTitle>

    <LevelBarRow>
      <LevelBarStack>
        <SensorValue :source="HEAT_RECOVERY_SOURCES.stateOfCharge">
          <LevelBar
            :aria-label="t('heatStateOfCharge')"
            scale="heating"
            :reserve="HEAT_STORAGE_RESERVE"
          />
        </SensorValue>
        <LevelBarLabels>
          <LevelBarLabel :at="0"><FieldRenderer.Percentage :value="0" /></LevelBarLabel>
          <LevelBarLabel :at="HEAT_STORAGE_RESERVE">
            <FieldRenderer.Percentage :value="HEAT_STORAGE_RESERVE" />
          </LevelBarLabel>
          <LevelBarLabel :at="1"><FieldRenderer.Percentage :value="1" /></LevelBarLabel>
        </LevelBarLabels>
        <LevelBarLabels>
          <LevelBarLabel :at="0">0</LevelBarLabel>
          <LevelBarLabel :at="HEAT_STORAGE_RESERVE">
            <FieldRenderer.Energy
              :value="HEAT_STORAGE_RESERVE * HEAT_STORAGE_CAPACITY"
              :format-options="{ maximumFractionDigits: 2 }"
            />
          </LevelBarLabel>
          <LevelBarLabel :at="1">
            <FieldRenderer.Energy
              :value="HEAT_STORAGE_CAPACITY"
              :format-options="{ maximumFractionDigits: 2 }"
            />
          </LevelBarLabel>
        </LevelBarLabels>
      </LevelBarStack>

      <LevelBarValues class="w-18.25 gap-1.5">
        <span class="text-base leading-4 font-bold">
          <SensorValue :source="HEAT_RECOVERY_SOURCES.stateOfCharge">
            <FieldRenderer.Percentage />
          </SensorValue>
          {{ t("soc") }}
        </span>
        <SensorValue :source="HEAT_RECOVERY_SOURCES.energy">
          <FieldRenderer.Energy class="text-sm leading-3.5 font-medium" />
        </SensorValue>
      </LevelBarValues>
    </LevelBarRow>

    <LevelBarRow>
      <LevelBarStack>
        <SensorValue :source="HEAT_RECOVERY_SOURCES.power">
          <LevelBar
            :aria-label="t('heatPower')"
            :transform="toHeatLevel"
            scale="heating"
          />
        </SensorValue>
        <LevelBarLabels>
          <LevelBarLabel :at="0"><FieldRenderer.Percentage :value="0" /></LevelBarLabel>
          <LevelBarLabel :at="1"><FieldRenderer.Percentage :value="1" /></LevelBarLabel>
        </LevelBarLabels>
      </LevelBarStack>
      <LevelBarValues class="w-18.25 items-center text-base leading-4 font-bold">
        <SensorValue :source="HEAT_RECOVERY_SOURCES.power">
          <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
        </SensorValue>
      </LevelBarValues>
    </LevelBarRow>
  </ConningCardSection>
</template>
