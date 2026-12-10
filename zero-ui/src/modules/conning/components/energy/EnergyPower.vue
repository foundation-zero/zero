<script setup lang="ts">
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import {
  ConningCardGroup,
  ConningCardGroupTitle,
  ConningCardSection,
  ConningCardSectionTitle,
} from "../conning-card";
import { Legend, LegendItem, LegendSwatch } from "../legend";
import {
  LEVEL_BAR_SCALES,
  LevelBar,
  LevelBarLabel,
  LevelBarLabels,
  LevelBarRow,
  LevelBarStack,
  LevelBarValues,
} from "../level-bar";
import { POWER_GROUPS, POWER_MAX, POWER_SOURCES } from "./energy.consts";

/** A power bar fills with its magnitude, whether it is consumed or generated. */
const toPowerLevel = (watts: number) => Math.abs(watts) / POWER_MAX;

const t = tScoped("conning.energy");
</script>

<template>
  <ConningCardSection class="gap-6">
    <div class="flex flex-col gap-2">
      <ConningCardSectionTitle>{{ t("power") }}</ConningCardSectionTitle>

      <LevelBarRow>
        <LevelBarStack class="gap-2">
          <SensorValue :source="POWER_SOURCES.net">
            <LevelBar
              :aria-label="t('net')"
              :transform="toPowerLevel"
              scale="netto"
            />
          </SensorValue>
          <SensorValue :source="POWER_SOURCES.consumption">
            <LevelBar
              :aria-label="t('consumption')"
              :transform="toPowerLevel"
              scale="consumption"
              size="sm"
            />
          </SensorValue>
          <SensorValue :source="POWER_SOURCES.generation">
            <LevelBar
              :aria-label="t('generation')"
              :transform="toPowerLevel"
              scale="generation"
              size="sm"
            />
          </SensorValue>
          <LevelBarLabels>
            <!-- Zero needs no unit, as on the other scales; a renderer would call it 0 W. -->
            <LevelBarLabel :at="0">{{ t("minOf", { value: 0 }) }}</LevelBarLabel>
            <LevelBarLabel :at="1">
              <i18n-t
                keypath="conning.energy.maxOf"
                scope="global"
              >
                <template #value>
                  <FieldRenderer.Power
                    :value="POWER_MAX"
                    :format-options="{ maximumFractionDigits: 2 }"
                  />
                </template>
              </i18n-t>
            </LevelBarLabel>
          </LevelBarLabels>
          <Legend class="text-sm leading-3.5 font-medium">
            <LegendItem>
              <LegendSwatch :class="LEVEL_BAR_SCALES.netto.swatch" />
              {{ t("net") }}
            </LegendItem>
            <LegendItem>
              <LegendSwatch :class="LEVEL_BAR_SCALES.consumption.swatch" />
              {{ t("consumption") }}
            </LegendItem>
            <LegendItem>
              <LegendSwatch :class="LEVEL_BAR_SCALES.generation.swatch" />
              {{ t("generation") }}
            </LegendItem>
          </Legend>
        </LevelBarStack>

        <LevelBarValues class="w-16 items-start gap-1 self-start">
          <SensorValue :source="POWER_SOURCES.net">
            <FieldRenderer.Power
              class="text-base leading-4 font-medium"
              :format-options="{ signDisplay: 'exceptZero' }"
            />
          </SensorValue>
          <div class="flex flex-col gap-0.5 text-xs leading-3 text-muted-foreground">
            <SensorValue :source="POWER_SOURCES.consumption">
              <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
            </SensorValue>
            <SensorValue :source="POWER_SOURCES.generation">
              <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
            </SensorValue>
          </div>
        </LevelBarValues>
      </LevelBarRow>
    </div>

    <div class="flex flex-col gap-2">
      <ConningCardGroup
        v-for="{ group, scale, power } in POWER_GROUPS"
        :key="group"
      >
        <ConningCardGroupTitle>{{ t(`powerGroups.${group}`) }}</ConningCardGroupTitle>
        <LevelBarRow>
          <LevelBarStack>
            <SensorValue :source="power">
              <LevelBar
                :aria-label="t(`powerGroups.${group}`)"
                :transform="toPowerLevel"
                :scale="scale"
                size="sm"
              />
            </SensorValue>
            <LevelBarLabels>
              <LevelBarLabel :at="0">{{ t("min") }}</LevelBarLabel>
              <LevelBarLabel :at="1">{{ t("max") }}</LevelBarLabel>
            </LevelBarLabels>
          </LevelBarStack>
          <LevelBarValues
            class="h-7 w-16 items-center justify-center text-sm leading-3.5 font-semibold"
          >
            <SensorValue :source="power">
              <FieldRenderer.Power :format-options="{ signDisplay: 'exceptZero' }" />
            </SensorValue>
          </LevelBarValues>
        </LevelBarRow>
      </ConningCardGroup>
    </div>
  </ConningCardSection>
</template>
