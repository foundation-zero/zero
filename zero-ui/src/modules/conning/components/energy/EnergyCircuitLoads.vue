<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import { PropertyLabel, PropertyLine, PropertyList, PropertyValue } from "../property-list";
import { CIRCUIT_LOADS } from "./energy.consts";

const t = tScoped("conning.energy");
</script>

<template>
  <ConningCardSection>
    <ConningCardSectionTitle>{{ t("circuitLoads") }}</ConningCardSectionTitle>

    <PropertyList variant="filled">
      <PropertyLine
        v-for="{ circuit, current } in CIRCUIT_LOADS"
        :key="circuit"
      >
        <PropertyLabel>{{ t(`circuits.${circuit}`) }}</PropertyLabel>
        <PropertyValue class="ml-auto w-24.5 flex-none justify-center">
          <SensorValue :source="current">
            <FieldRenderer.Current />
          </SensorValue>
        </PropertyValue>
      </PropertyLine>
    </PropertyList>
  </ConningCardSection>
</template>
