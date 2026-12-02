<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ConningCardSection, ConningCardSectionTitle } from "../conning-card";
import { MAST_BASE_LOAD_SOURCES, MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";
import MastBoat from "./MastBoat.vue";
import MastLoadArrow from "./MastLoadArrow.vue";
import MastLoadLabel from "./MastLoadLabel.vue";
import MastLoadLabels from "./MastLoadLabels.vue";
import MastLoadName from "./MastLoadName.vue";
import MastLoads from "./MastLoads.vue";
import MastLoadsDrawing from "./MastLoadsDrawing.vue";
import MastLoadValue from "./MastLoadValue.vue";
import MastWaterline from "./MastWaterline.vue";

const t = tScoped("conning.sailing");
</script>

<template>
  <ConningCardSection class="gap-0">
    <ConningCardSectionTitle>{{ t("mastBaseLoads") }}</ConningCardSectionTitle>
    <MastLoads>
      <MastLoadsDrawing>
        <MastBoat v-bind="loads.boat" />
        <MastWaterline
          :from="loads.boat.x"
          :to="loads.width - loads.boat.x"
        />
        <MastLoadArrow
          v-for="{ mast, x, top, line } in loads.masts"
          :key="mast"
          :x="x"
          :top="top"
          :line="line"
        />
      </MastLoadsDrawing>
      <MastLoadLabels>
        <MastLoadLabel
          v-for="{ mast, x } in loads.masts"
          :key="mast"
          :x="x"
        >
          <MastLoadName>{{ t(`groups.${mast}`) }}</MastLoadName>
          <MastLoadValue>
            <SensorValue :source="MAST_BASE_LOAD_SOURCES[mast]">
              <FieldRenderer.Tonnes />
            </SensorValue>
          </MastLoadValue>
        </MastLoadLabel>
      </MastLoadLabels>
    </MastLoads>
  </ConningCardSection>
</template>
