<script setup lang="ts">
import { DerivedValue, SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { Compass, CompassArrow, CompassBoat, CompassLine, CompassWedge } from "../compass";
import { Legend, LegendItem, LegendSwatch } from "../legend";
import { NAVIGATION_SOURCES as SOURCES } from "./navigation.consts";
import { getRelativeBearing } from "./navigation.utils";

/** The true and apparent wind, the heading and the bearing, on a compass and in its legend. */
const t = tScoped("conning.navigation");
</script>

<template>
  <div class="flex flex-col items-center gap-4">
    <Compass :aria-label="t('compass')">
      <SensorValue :source="SOURCES.heading">
        <CompassBoat>
          <CompassLine
            :angle="0"
            class="text-energy-netto-low"
          />
          <SensorValue :source="SOURCES.apparentWindAngle">
            <CompassArrow class="text-attention" />
          </SensorValue>
        </CompassBoat>
      </SensorValue>
      <SensorValue :source="SOURCES.trueWindDirection">
        <CompassArrow class="text-brand" />
      </SensorValue>
      <SensorValue
        v-slot="{ value: heading }"
        :source="SOURCES.heading"
      >
        <SensorValue :source="SOURCES.bearing">
          <CompassWedge
            :from="heading"
            class="text-energy-netto-high"
          />
          <CompassLine class="text-energy-netto-high" />
        </SensorValue>
      </SensorValue>
    </Compass>

    <Legend class="w-full flex-col pt-2 text-xs leading-3">
      <LegendItem>
        <LegendSwatch class="bg-brand" />
        <span>
          {{ t("twd") }}:
          <SensorValue :source="SOURCES.trueWindDirection"><FieldRenderer.Degree /></SensorValue>
        </span>
      </LegendItem>
      <LegendItem class="items-start">
        <LegendSwatch class="mt-1 bg-brand" />
        <span class="flex flex-col gap-2">
          <span>
            {{ t("twa") }}:
            <SensorValue :source="SOURCES.trueWindAngle"><FieldRenderer.Degree /></SensorValue>
          </span>
          <span>
            {{ t("tws") }}:
            <SensorValue :source="SOURCES.trueWindSpeed"><FieldRenderer.Knots /></SensorValue>
          </span>
        </span>
      </LegendItem>
      <LegendItem class="items-start">
        <LegendSwatch class="mt-1 bg-attention" />
        <span class="flex flex-col gap-2">
          <span>
            {{ t("awa") }}:
            <SensorValue :source="SOURCES.apparentWindAngle"><FieldRenderer.Degree /></SensorValue>
          </span>
          <span>
            {{ t("aws") }}:
            <SensorValue :source="SOURCES.apparentWindSpeed"><FieldRenderer.Knots /></SensorValue>
          </span>
        </span>
      </LegendItem>
      <LegendItem>
        <LegendSwatch class="bg-energy-netto-low" />
        <span>
          {{ t("heading") }}:
          <SensorValue :source="SOURCES.heading"><FieldRenderer.Degree /></SensorValue>
        </span>
      </LegendItem>
      <LegendItem>
        <LegendSwatch class="bg-energy-netto-high" />
        <span>
          {{ t("bearing") }}:
          <SensorValue
            v-slot="{ value: bearing }"
            :source="SOURCES.bearing"
          >
            <FieldRenderer.Degree />
            /
            <SensorValue
              v-slot="{ value: heading }"
              :source="SOURCES.heading"
            >
              <DerivedValue :value="getRelativeBearing(bearing, heading)">
                <FieldRenderer.RelativeBearing />
              </DerivedValue>
            </SensorValue>
          </SensorValue>
        </span>
      </LegendItem>
    </Legend>
  </div>
</template>
