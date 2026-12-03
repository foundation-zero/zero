<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import { Segment, Segments } from "../segments";
import { STATION_IN_COMMAND_SOURCE, STATIONS } from "./sailing.consts";
import { isValue } from "./sailing.utils";

const t = tScoped("conning.sailing");
</script>

<template>
  <ConningCardSection>
    <ConningCardSectionTitle>{{ t("stationInCommand") }}</ConningCardSectionTitle>
    <SensorValue
      v-slot="{ value }"
      :source="STATION_IN_COMMAND_SOURCE"
    >
      <Segments>
        <Segment
          v-for="station in STATIONS"
          :key="station"
          :active="isValue(value, station)"
        >
          {{ t(`stations.${station}`) }}
        </Segment>
      </Segments>
    </SensorValue>
  </ConningCardSection>
</template>
