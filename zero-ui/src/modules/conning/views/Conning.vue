<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { MockProvider } from "@/modules/thrapp/mimics/providers";
import { RiFlashlightLine, RiSailboatLine } from "@remixicon/vue";
import { ConningCard, ConningCardTitle } from "../components/conning-card";
import {
  EnergyBatteries,
  EnergyCircuitLoads,
  EnergyHeatRecovery,
  EnergyPower,
} from "../components/energy";
import { SectionPlaceholder } from "../components/section-placeholder";

const t = tScoped("conning.sections");
</script>

<template>
  <!-- Nothing the page shows is served yet, so its placeholder sources read from the mock. -->
  <MockProvider>
    <!--
      Designed for the 1920 × 1080 kiosk: the side columns keep their size, the ship takes the rest.
      A card never gets shorter than its content; on a lower screen the page scrolls instead.
    -->
    <div class="grid flex-1 grid-cols-[360px_160px_minmax(0,1fr)_160px_360px] gap-4 p-6">
      <ConningCard size="lg">
        <ConningCardTitle>
          <RiFlashlightLine />
          {{ t("energy") }}
        </ConningCardTitle>
        <EnergyBatteries />
        <EnergyCircuitLoads />
        <EnergyPower />
        <EnergyHeatRecovery />
      </ConningCard>

      <div class="flex flex-col justify-center gap-[100px]">
        <ConningCard class="h-44">
          <ConningCardTitle>{{ t("thrusterFwd") }}</ConningCardTitle>
        </ConningCard>
        <ConningCard class="h-44">
          <ConningCardTitle>{{ t("thrusterAft") }}</ConningCardTitle>
        </ConningCard>
        <ConningCard class="h-23">
          <ConningCardTitle>{{ t("pvt") }}</ConningCardTitle>
        </ConningCard>
      </div>

      <SectionPlaceholder :title="t('ship')" />

      <div class="flex flex-col gap-4">
        <ConningCard class="h-73">
          <ConningCardTitle>{{ t("windAndDirection") }}</ConningCardTitle>
        </ConningCard>
        <ConningCard class="h-19">
          <ConningCardTitle>{{ t("speed") }}</ConningCardTitle>
        </ConningCard>
        <ConningCard class="h-45.5">
          <ConningCardTitle>{{ t("rudderAngle") }}</ConningCardTitle>
        </ConningCard>
        <ConningCard class="h-40.75">
          <ConningCardTitle>{{ t("heel") }}</ConningCardTitle>
        </ConningCard>
      </div>

      <ConningCard size="lg">
        <ConningCardTitle>
          <RiSailboatLine />
          {{ t("sailing") }}
        </ConningCardTitle>
      </ConningCard>
    </div>
  </MockProvider>
</template>
