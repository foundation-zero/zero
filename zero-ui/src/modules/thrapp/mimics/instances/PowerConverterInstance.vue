<script setup lang="ts">
import { reactiveOmit } from "@vueuse/core";
import { MimicComponentInstanceProps } from ".";
import { MimicTooltipTrigger, TooltipComponentContext } from "../../components/tooltip";
import { MimicComponentType } from "../../types";
import { AssetBox, AssetBoxTitle, AssetBoxTitleText } from "../components/asset-box";
import {
  POWER_CONVERTER_HEIGHT,
  POWER_CONVERTER_ICONS,
  POWER_CONVERTER_TEMPERATURE_FIELDS,
  POWER_CONVERTER_WIDTH,
} from "../components/power-converter";
import {
  ValueList,
  ValueListDeltaTItem,
  ValueListHeatPowerItem,
  ValueListPowerItem,
  ValueListSeparator,
  ValueListTemperatureItem,
} from "../components/value-list";
import { YardTag } from "../components/yard-tag";
import { getMimicDataProvider, SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";

const props = withDefaults(
  defineProps<
    MimicComponentInstanceProps &
      TooltipComponentContext<MimicComponentType.PowerConverter> & {
        width?: number | string;
        height?: number | string;
        forceHeight?: boolean;
      }
  >(),
  {
    width: POWER_CONVERTER_WIDTH,
    height: POWER_CONVERTER_HEIGHT,
    forceHeight: true,
  },
);

const { getComponentState } = getMimicDataProvider();
const state = getComponentState();
const forwardedProps = reactiveOmit(props, ["registerField", "type"]);
</script>

<template>
  <MimicTooltipTrigger :data="props">
    <AssetBox
      v-bind="forwardedProps"
      :state="state"
    >
      <YardTag>{{ tooltip?.yardTag }}</YardTag>
      <AssetBoxTitle class="gap-2 py-1">
        <component
          :is="POWER_CONVERTER_ICONS[source[0]]"
          class="size-6"
        />
        <AssetBoxTitleText :text="tooltip?.title" />
      </AssetBoxTitle>

      <SensorValue
        :source="source"
        field="active"
      >
        <FieldRenderer.HeatPumpMode />
      </SensorValue>

      <ValueList
        dense
        class="pt-1"
      >
        <ValueListSeparator />
        <template v-if="sensors.heatTransfer">
          <ValueListHeatPowerItem :source="sensors.heatTransfer" />
          <ValueListDeltaTItem :source="sensors.heatTransfer" />
        </template>
        <!-- The field fits its source's kind; the item's type can't follow a union of kinds. -->
        <ValueListTemperatureItem
          class="text-brand"
          :source="source"
          :field="POWER_CONVERTER_TEMPERATURE_FIELDS[source[0]] as never"
          temperature-label="internal"
        />
        <ValueListPowerItem
          :source="source"
          field="power"
        />
        <ValueListSeparator />
      </ValueList>
    </AssetBox>
  </MimicTooltipTrigger>
</template>
