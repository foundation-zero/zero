<script setup lang="ts">
import { formatPercentage, tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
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
  HEAT_RECOVERY_SOURCES,
  HEAT_STORAGE_CAPACITY_KWH,
  HEAT_STORAGE_RESERVE,
} from "./energy.consts";
import { formatScaleValue, formatSignedPower } from "./energy.utils";

const t = tScoped("conning.energy");
const tUnits = tScoped("units");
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
          <LevelBarLabel :at="0">{{ formatPercentage.default(0) }}</LevelBarLabel>
          <LevelBarLabel :at="HEAT_STORAGE_RESERVE">
            {{ formatPercentage.default(HEAT_STORAGE_RESERVE * 100) }}
          </LevelBarLabel>
          <LevelBarLabel :at="1">{{ formatPercentage.default(100) }}</LevelBarLabel>
        </LevelBarLabels>
        <LevelBarLabels>
          <LevelBarLabel :at="0">0</LevelBarLabel>
          <LevelBarLabel :at="HEAT_STORAGE_RESERVE">
            {{
              formatScaleValue(
                HEAT_STORAGE_RESERVE * HEAT_STORAGE_CAPACITY_KWH,
                tUnits("kilowatthours"),
              )
            }}
          </LevelBarLabel>
          <LevelBarLabel :at="1">
            {{ formatScaleValue(HEAT_STORAGE_CAPACITY_KWH, tUnits("kilowatthours")) }}
          </LevelBarLabel>
        </LevelBarLabels>
      </LevelBarStack>

      <LevelBarValues class="w-18.25 gap-3">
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
            scale="heating"
          />
        </SensorValue>
        <LevelBarLabels>
          <LevelBarLabel :at="0">{{ formatPercentage.default(0) }}</LevelBarLabel>
          <LevelBarLabel :at="1">{{ formatPercentage.default(100) }}</LevelBarLabel>
        </LevelBarLabels>
      </LevelBarStack>
      <LevelBarValues class="w-18.25 items-center text-base leading-4 font-bold">
        <SensorValue :source="HEAT_RECOVERY_SOURCES.power">
          <FieldRenderer.Power :format="formatSignedPower" />
        </SensorValue>
      </LevelBarValues>
    </LevelBarRow>
  </ConningCardSection>
</template>
