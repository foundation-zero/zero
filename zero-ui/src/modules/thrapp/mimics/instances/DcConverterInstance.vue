<script setup lang="ts">
import { ZiDcConverter } from "@/modules/common/components/icons";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { reactiveOmit } from "@vueuse/core";
import { first, last } from "lodash";
import { computed } from "vue";
import { MimicComponentInstanceProps } from ".";
import { MimicTooltipTrigger, TooltipComponentContext } from "../../components/tooltip";
import { MimicComponentType } from "../../types";
import { AssetBox, AssetBoxTitle, AssetBoxTitleText } from "../components/asset-box";
import {
  DC_CONVERTER_HEIGHT,
  DC_CONVERTER_WIDTH,
  DcConverterActiveCount,
} from "../components/dc-converter";
import DcConverterStatus from "../components/dc-converter/DcConverterStatus.vue";
import {
  ValueList,
  ValueListDeltaTItem,
  ValueListHeatPowerItem,
  ValueListPowerItem,
  ValueListSeparator,
  ValueListTemperatureItem,
} from "../components/value-list";
import { YardTag } from "../components/yard-tag";
import { getMimicDataProvider, ModuleField } from "../providers";
import { FieldRenderer } from "../renderers";

const props = withDefaults(
  defineProps<
    MimicComponentInstanceProps &
      TooltipComponentContext<MimicComponentType.DcConverter> & {
        width?: number | string;
        height?: number | string;
        forceHeight?: boolean;
      }
  >(),
  {
    width: DC_CONVERTER_WIDTH,
    height: DC_CONVERTER_HEIGHT,
    forceHeight: true,
  },
);

const { getComponentState, getSensorValue } = getMimicDataProvider();

const state = getComponentState();

const converterSensors = props.custom.converters.map((converter) => getSensorValue(converter));
const converterActive = computed(() =>
  converterSensors.map(({ value: sensor }) => sensor?.active?.value),
);

const forwardedProps = reactiveOmit(props, ["registerField", "type"]);
</script>

<template>
  <MimicTooltipTrigger :data="props">
    <AssetBox
      v-bind="forwardedProps"
      :state="state"
    >
      <div class="flex items-center justify-between">
        <YardTag class="flex flex-row-reverse items-center gap-0">
          <FieldRenderer.Source
            v-if="custom.converters.length"
            class="text-3xs text-muted-foreground"
            :source="first(custom.converters)"
          />
          <template v-if="custom.converters.length > 1">
            -
            <FieldRenderer.Source
              class="text-3xs text-muted-foreground"
              :source="last(custom.converters)"
            />
          </template>
        </YardTag>
        <DcConverterStatus :sources="custom.converters" />
      </div>
      <AssetBoxTitle class="gap-2 py-1">
        <ZiDcConverter />
        <AssetBoxTitleText :text="tooltip?.title" />
      </AssetBoxTitle>

      <DcConverterActiveCount :active="converterActive" />

      <ValueList
        dense
        class="pt-1"
      >
        <ValueListSeparator />

        <ValueListHeatPowerItem :source="sensors.heatTransfer" />
        <ValueListDeltaTItem :source="sensors.heatTransfer" />
        <ValueListTemperatureItem
          v-if="source[0] === SensorComponentType.UgridGroup"
          class="text-brand"
          :source="source as ModuleField<SensorComponentType.UgridGroup>"
          field="maxTempPowerStage"
          temperature-label="internal"
        />
        <ValueListTemperatureItem
          v-if="source[0] === SensorComponentType.BrightloopGroup"
          class="text-brand"
          :source="source as ModuleField<SensorComponentType.BrightloopGroup>"
          field="maxChannelTemperature"
          temperature-label="internal"
        />
        <ValueListPowerItem
          :source="source"
          field="totalPower"
        />

        <ValueListSeparator />
      </ValueList>
    </AssetBox>
  </MimicTooltipTrigger>
</template>
