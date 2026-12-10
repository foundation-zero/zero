<script setup lang="ts">
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { ModeChip } from "../mode-chip";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import type { ThrusterSources } from "./thrusters.types";

/** A thruster's mode, its PCS mode and its readings. */
const props = defineProps<{ sources: ThrusterSources }>();

const t = tScoped("conning.thrusters");
</script>

<template>
  <SensorValue :source="props.sources.mode">
    <FieldRenderer.ThrusterModePill class="flex justify-center" />
  </SensorValue>
  <ModeChip>
    <SensorValue :source="props.sources.pcsMode">
      <FieldRenderer.Auto />
    </SensorValue>
  </ModeChip>
  <PropertyList>
    <PropertyLine>
      <PropertyLabel>{{ t("pitch") }}</PropertyLabel>
      <PropertyValue>
        <SensorValue :source="props.sources.pitch"><FieldRenderer.Degree /></SensorValue>
      </PropertyValue>
    </PropertyLine>
    <PropertyLine>
      <PropertyLabel>{{ t("speed") }}</PropertyLabel>
      <PropertyValue>
        <SensorValue :source="props.sources.speed"><FieldRenderer.RotationalSpeed /></SensorValue>
      </PropertyValue>
    </PropertyLine>
    <PropertyLine>
      <PropertyLabel>{{ t("power") }}</PropertyLabel>
      <PropertyValue>
        <SensorValue :source="props.sources.power"><FieldRenderer.Power /></SensorValue>
      </PropertyValue>
    </PropertyLine>
    <PropertyLine>
      <PropertyLabel>{{ t("torque") }}</PropertyLabel>
      <PropertyValue>
        <SensorValue :source="props.sources.torque"><FieldRenderer.Torque /></SensorValue>
      </PropertyValue>
    </PropertyLine>
    <PropertyLine>
      <PropertyLabel>{{ t("oilTemperature") }}</PropertyLabel>
      <PropertyValue>
        <SensorValue :source="props.sources.oilTemperature">
          <FieldRenderer.Temperature />
        </SensorValue>
      </PropertyValue>
    </PropertyLine>
  </PropertyList>
</template>
