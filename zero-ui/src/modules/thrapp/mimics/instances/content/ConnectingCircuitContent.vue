<script setup lang="ts">
import { RiArrowDownLine, RiArrowUpLine } from "@remixicon/vue";
import { MimicComponentInstanceProps } from "..";
import { TooltipComponentContext } from "../../../components/tooltip";
import { MimicComponentType } from "../../../types";
import { CircuitBox, CircuitBoxTitle } from "../../components/circuit-box";
import { ModeBadges, ModeBadgeSize } from "../../components/mode-badge";
import {
  ValueList,
  ValueListDeltaTItem,
  ValueListFlowItem,
  ValueListHeatPowerItem,
  ValueListSeparator,
  ValueListTemperatureItem,
} from "../../components/value-list";
import { getMimicDataProvider } from "../../providers";

defineProps<
  MimicComponentInstanceProps & TooltipComponentContext<MimicComponentType.ConnectingCircuit>
>();

const { getComponentState } = getMimicDataProvider();
const state = getComponentState();
</script>

<template>
  <CircuitBox :state="state">
    <CircuitBoxTitle class="gap-1 py-1">
      <span class="flex max-w-full flex-nowrap">
        <RiArrowUpLine class="size-3 text-muted-foreground" />
        <RiArrowDownLine class="size-3 text-muted-foreground" />
      </span>
      {{ custom.circuitName }}
    </CircuitBoxTitle>

    <ModeBadges
      :module="custom.modeModule"
      :targets="custom.modeTargets"
      :size="ModeBadgeSize.Circuit"
    />

    <ValueList
      dense
      class="pt-1"
    >
      <ValueListHeatPowerItem :source="source" />
      <ValueListSeparator />
      <ValueListDeltaTItem :source="source" />
      <ValueListTemperatureItem
        class="text-xs"
        :source="source"
        :field="custom.inverted ? 'temperatureReturn' : 'temperatureSupply'"
        temperature-label="in"
      />
      <ValueListTemperatureItem
        class="text-xs"
        :source="source"
        :field="custom.inverted ? 'temperatureSupply' : 'temperatureReturn'"
        temperature-label="out"
      />
      <ValueListFlowItem
        v-if="!custom.unmeasuredFlow"
        :source="source"
      />
      <ValueListSeparator />
    </ValueList>
  </CircuitBox>
</template>
