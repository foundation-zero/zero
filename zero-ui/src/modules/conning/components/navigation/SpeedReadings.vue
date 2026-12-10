<script setup lang="ts">
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import { NAVIGATION_SOURCES as SOURCES } from "./navigation.consts";

const t = tScoped("conning.navigation");
</script>

<template>
  <PropertyList class="gap-2">
    <PropertyLine class="pr-2">
      <PropertyLabel>{{ t("sog") }}</PropertyLabel>
      <PropertyValue class="text-sm leading-3 font-semibold">
        <SensorValue :source="SOURCES.speedOverGround"><FieldRenderer.Knots /></SensorValue>
      </PropertyValue>
    </PropertyLine>
    <PropertyLine class="pr-2">
      <PropertyLabel>{{ t("stw") }}</PropertyLabel>
      <PropertyValue class="text-sm leading-3 font-semibold">
        <SensorValue :source="SOURCES.speedThroughWater"><FieldRenderer.Knots /></SensorValue>
      </PropertyValue>
    </PropertyLine>
  </PropertyList>
</template>
