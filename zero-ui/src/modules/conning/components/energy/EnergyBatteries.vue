<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import {
  ConningCardSection,
  ConningCardSectionHeader,
  ConningCardSectionTitle,
} from "../conning-card";
import {
  LevelBar,
  LevelBarLabel,
  LevelBarLabels,
  LevelBarRow,
  LevelBarStack,
  LevelBarValues,
} from "../level-bar";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import BatteryChargingBadge from "./BatteryChargingBadge.vue";
import { BATTERY_CAPACITY, BATTERY_RESERVE, BATTERY_SOURCES } from "./energy.consts";
import { getChargingFlow, toChargingState } from "./energy.utils";

const t = tScoped("conning.energy");
</script>

<template>
  <ConningCardSection class="gap-3">
    <ConningCardSectionHeader>
      <ConningCardSectionTitle>{{ t("batteries") }}</ConningCardSectionTitle>
      <SensorValue :source="BATTERY_SOURCES.chargingState">
        <BatteryChargingBadge />
      </SensorValue>
    </ConningCardSectionHeader>

    <LevelBarRow>
      <LevelBarStack>
        <SensorValue
          v-slot="{ value: chargingState }"
          :source="BATTERY_SOURCES.chargingState"
        >
          <SensorValue :source="BATTERY_SOURCES.stateOfCharge">
            <LevelBar
              :aria-label="t('stateOfCharge')"
              :reserve="BATTERY_RESERVE"
              :flow="getChargingFlow(toChargingState(chargingState))"
            />
          </SensorValue>
        </SensorValue>
        <LevelBarLabels>
          <LevelBarLabel :at="0"><FieldRenderer.Percentage :value="0" /></LevelBarLabel>
          <LevelBarLabel :at="BATTERY_RESERVE">
            <FieldRenderer.Percentage :value="BATTERY_RESERVE" />
          </LevelBarLabel>
          <LevelBarLabel :at="1"><FieldRenderer.Percentage :value="1" /></LevelBarLabel>
        </LevelBarLabels>
        <LevelBarLabels>
          <LevelBarLabel :at="0">0</LevelBarLabel>
          <LevelBarLabel :at="BATTERY_RESERVE">
            <FieldRenderer.Energy
              :value="BATTERY_RESERVE * BATTERY_CAPACITY"
              :format-options="{ maximumFractionDigits: 2 }"
            />
          </LevelBarLabel>
          <LevelBarLabel :at="1">
            <FieldRenderer.Energy
              :value="BATTERY_CAPACITY"
              :format-options="{ maximumFractionDigits: 2 }"
            />
          </LevelBarLabel>
        </LevelBarLabels>
      </LevelBarStack>

      <LevelBarValues class="w-18.25 gap-1.5">
        <span class="text-base leading-4 font-bold">
          <SensorValue :source="BATTERY_SOURCES.stateOfCharge">
            <FieldRenderer.Percentage />
          </SensorValue>
          {{ t("soc") }}
        </span>
        <SensorValue :source="BATTERY_SOURCES.energy">
          <FieldRenderer.Energy class="text-sm leading-3.5 font-medium" />
        </SensorValue>
      </LevelBarValues>
    </LevelBarRow>

    <PropertyList
      variant="filled"
      class="py-0"
    >
      <!-- A lone line keeps the box at the design's 28 px, borders included. -->
      <PropertyLine class="h-6.5">
        <PropertyLabel>{{ t("timeToFull") }}</PropertyLabel>
        <PropertyValue>
          <SensorValue :source="BATTERY_SOURCES.timeToFull">
            <FieldRenderer.TimeRemaining />
          </SensorValue>
        </PropertyValue>
      </PropertyLine>
    </PropertyList>
  </ConningCardSection>
</template>
