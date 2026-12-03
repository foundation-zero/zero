<script setup lang="ts">
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiRepeatLine } from "@remixicon/vue";
import { first, last, sortBy, uniq } from "lodash";
import { useRouter } from "vue-router";
import { useTranslations } from ".";
import {
  getTooltipContext,
  MimicTooltip,
  NoopTooltipProvider,
  TooltipComponentContext,
} from "../../components/tooltip";
import { TooltipList, TooltipListHeader, TooltipListItem } from "../../components/tooltip-list";
import TooltipListItemActionButton from "../../components/tooltip-list/TooltipListItemActionButton.vue";
import { MimicComponentType } from "../../types";
import { SensorGraph } from "../components/sensor-graph";
import { YardTag } from "../components/yard-tag";
import { DcConverterInstance } from "../instances";
import { ModuleField, SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import * as Partials from "./partials";
const { actions, items, labels } = useTranslations();

const props = defineProps<TooltipComponentContext<MimicComponentType.DcConverter>>();

const { currentRoute } = useRouter();

const converters = props.custom.converters;

const { findTooltipContext } = getTooltipContext();
const yardTags = sortBy(
  converters.map((converter) => findTooltipContext(converter)[0]?.tooltip?.yardTag),
);
const yardTagRange = uniq([first(yardTags), last(yardTags)]).join("-");
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <DcConverterInstance
          v-bind="props"
          force-height
        />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ yardTagRange }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <Partials.ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        :device="tooltip?.technicalName ? `${tooltip.technicalName}-heat` : undefined"
        type="heat_transfers"
        :field="['heat', 'flow', 'delta_t']"
      />
      <Partials.ManualControl />
    </TooltipList>

    <TooltipList>
      <TooltipListItem v-if="props.custom.mimic">
        &nbsp;
        <RouterLink
          v-slot="{ navigate }"
          custom
          :to="{ name: currentRoute.name, params: { module: props.custom.mimic } }"
        >
          <TooltipListItemActionButton @click="navigate">
            <RiRepeatLine />
            {{ actions("viewCircuitMimic") }}
          </TooltipListItemActionButton>
        </RouterLink>
      </TooltipListItem>

      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <Partials.ConverterStates
        :converters="converters"
        label="yardTag"
      />

      <Partials.ExchangeCircuit
        :source="sensors.heatTransfer"
        heat-label="heatGeneration"
      />

      <SensorValue
        v-if="source[0] === SensorComponentType.UgridGroup"
        :source="source as ModuleField<SensorComponentType.UgridGroup>"
        field="maxTempPowerStage"
      >
        <Partials.ListItem no-source>
          {{ items("internalTemperatureMax") }}
          <template #value>
            <FieldRenderer.Temperature />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        v-if="source[0] === SensorComponentType.BrightloopGroup"
        :source="source as ModuleField<SensorComponentType.BrightloopGroup>"
        field="maxChannelTemperature"
      >
        <Partials.ListItem no-source>
          {{ items("internalTemperatureMax") }}
          <template #value>
            <FieldRenderer.Temperature />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <Partials.ConverterRows
        :converters="converters"
        label="yardTag"
      >
        <template #renderer="{ source: converter }">
          <SensorValue
            v-if="converter[0] === SensorComponentType.Ugrid"
            :source="converter as ModuleField<SensorComponentType.Ugrid>"
            field="tempPowerStage"
          >
            <FieldRenderer.Temperature />
          </SensorValue>
          <SensorValue
            v-else
            :source="converter as ModuleField<SensorComponentType.Brightloop>"
            field="maxChannelTemperature"
          >
            <FieldRenderer.Temperature />
          </SensorValue>
        </template>
      </Partials.ConverterRows>

      <SensorValue
        :source="source"
        field="totalPower"
      >
        <Partials.ListItem no-source>
          {{ items("powerSum") }}
          <template #value>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <Partials.ConverterRows
        :converters="converters"
        label="yardTag"
      >
        <template #renderer="{ source: converter }">
          <SensorValue
            :source="converter as (typeof converters)[number]"
            field="power"
          >
            <FieldRenderer.Power />
          </SensorValue>
        </template>
      </Partials.ConverterRows>
    </TooltipList>
  </MimicTooltip>
</template>
