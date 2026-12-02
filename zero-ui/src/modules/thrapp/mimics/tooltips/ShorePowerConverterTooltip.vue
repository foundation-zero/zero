<script setup lang="ts">
import { RiRepeatLine } from "@remixicon/vue";
import { useRouter } from "vue-router";
import { useTranslations } from ".";
import {
  MimicTooltip,
  NoopTooltipProvider,
  TooltipComponentContext,
} from "../../components/tooltip";
import { TooltipList, TooltipListHeader, TooltipListItem } from "../../components/tooltip-list";
import TooltipListItemActionButton from "../../components/tooltip-list/TooltipListItemActionButton.vue";
import { MimicComponentType } from "../../types";
import { SensorGraph } from "../components/sensor-graph";
import { YardTag } from "../components/yard-tag";
import { ShorePowerConverterInstance } from "../instances";
import { SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import * as Partials from "./partials";

const props = defineProps<TooltipComponentContext<MimicComponentType.ShorePowerConverter>>();

const { actions, labels, items } = useTranslations();

const { currentRoute } = useRouter();

const converters = props.custom.converters;
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <ShorePowerConverterInstance v-bind="props" />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ tooltip?.yardTag }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <Partials.ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        :device="tooltip?.technicalName ? `${tooltip.technicalName}-heat` : undefined"
        type="heat_transfers"
        :field="['heat', 'flow', 'delta_t']"
      />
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
      <!-- The converters share one yard tag, so their technical names tell them apart. -->
      <Partials.ConverterStates
        :converters="converters"
        label="technicalName"
      />

      <Partials.ExchangeCircuit
        :source="sensors.heatTransfer"
        heat-label="heatGeneration"
      />

      <SensorValue
        :source="source"
        field="maxEsiIgbtMaxTemperature"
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
        label="technicalName"
      >
        <template #renderer="{ source: converter }">
          <SensorValue
            :source="converter as (typeof converters)[number]"
            field="esiIgbtMaxTemperature"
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
        label="technicalName"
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
