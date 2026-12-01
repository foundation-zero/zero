<script setup lang="ts">
import { formatNumber, formatPercentage, tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import {
  ConningCardSection,
  ConningCardSectionHeader,
  ConningCardSectionTitle,
} from "../conning-card";
import { LevelBar, LevelBarLabel, LevelBarLabels } from "../level-bar";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import BatteryChargingBadge from "./BatteryChargingBadge.vue";
import { BATTERY_CAPACITY_MWH, BATTERY_RESERVE, BATTERY_SOURCES } from "./energy.consts";

const t = tScoped("conning.energy");
const tUnits = tScoped("units");

const formatMegawatthours = (value: number) =>
  `${formatNumber(0, { maximumFractionDigits: 2 })(value)} ${tUnits("megawatthours")}`;
</script>

<template>
  <ConningCardSection class="gap-3">
    <ConningCardSectionHeader>
      <ConningCardSectionTitle>{{ t("batteries") }}</ConningCardSectionTitle>
      <SensorValue :source="BATTERY_SOURCES.chargingState">
        <BatteryChargingBadge />
      </SensorValue>
    </ConningCardSectionHeader>

    <div class="flex items-center gap-4">
      <div class="flex min-w-0 flex-1 flex-col gap-1">
        <SensorValue :source="BATTERY_SOURCES.stateOfCharge">
          <LevelBar
            :aria-label="t('stateOfCharge')"
            :reserve="BATTERY_RESERVE"
          />
        </SensorValue>
        <LevelBarLabels>
          <LevelBarLabel :at="0">{{ formatPercentage.default(0) }}</LevelBarLabel>
          <LevelBarLabel :at="BATTERY_RESERVE">
            {{ formatPercentage.default(BATTERY_RESERVE * 100) }}
          </LevelBarLabel>
          <LevelBarLabel :at="1">{{ formatPercentage.default(100) }}</LevelBarLabel>
        </LevelBarLabels>
        <LevelBarLabels>
          <LevelBarLabel :at="0">0</LevelBarLabel>
          <LevelBarLabel :at="BATTERY_RESERVE">
            {{ formatMegawatthours(BATTERY_RESERVE * BATTERY_CAPACITY_MWH) }}
          </LevelBarLabel>
          <LevelBarLabel :at="1">{{ formatMegawatthours(BATTERY_CAPACITY_MWH) }}</LevelBarLabel>
        </LevelBarLabels>
      </div>

      <div class="text-foreground flex flex-col items-end gap-3.5 whitespace-nowrap">
        <span class="text-base leading-4 font-bold">
          <SensorValue :source="BATTERY_SOURCES.stateOfCharge">
            <FieldRenderer.Percentage />
          </SensorValue>
          {{ t("soc") }}
        </span>
        <SensorValue :source="BATTERY_SOURCES.energy">
          <FieldRenderer.Energy class="text-sm leading-3.5 font-medium" />
        </SensorValue>
      </div>
    </div>

    <PropertyList
      variant="filled"
      class="py-0"
    >
      <PropertyLine>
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
