<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import { WEATHER_SOURCES } from "./sailing.consts";

const t = tScoped("conning.sailing");

/** Whole degrees, as in the design. */
const WHOLE_CELSIUS = { style: "unit", unit: "celsius", maximumFractionDigits: 0 } as const;
</script>

<template>
  <ConningCardSection class="gap-1">
    <ConningCardSectionTitle>{{ t("weatherConditions") }}</ConningCardSectionTitle>
    <PropertyList size="lg">
      <PropertyLine>
        <PropertyLabel>{{ t("seaWaterTemperature") }}</PropertyLabel>
        <PropertyValue>
          <SensorValue :source="WEATHER_SOURCES.seaWaterTemperature">
            <FieldRenderer.Temperature :format-options="WHOLE_CELSIUS" />
          </SensorValue>
        </PropertyValue>
      </PropertyLine>
      <PropertyLine>
        <PropertyLabel>{{ t("barometricPressure") }}</PropertyLabel>
        <PropertyValue>
          <SensorValue :source="WEATHER_SOURCES.barometricPressure">
            <FieldRenderer.AtmosphericPressure />
          </SensorValue>
        </PropertyValue>
      </PropertyLine>
      <PropertyLine>
        <PropertyLabel>{{ t("outsideAirTemperature") }}</PropertyLabel>
        <PropertyValue>
          <SensorValue :source="WEATHER_SOURCES.outsideAirTemperature">
            <FieldRenderer.Temperature :format-options="WHOLE_CELSIUS" />
          </SensorValue>
        </PropertyValue>
      </PropertyLine>
    </PropertyList>
  </ConningCardSection>
</template>
