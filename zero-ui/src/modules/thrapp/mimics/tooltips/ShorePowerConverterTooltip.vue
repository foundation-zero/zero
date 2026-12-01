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
import { ShorePowerConverterInstance } from "../instances";
import { SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import * as Partials from "./partials";
import Circuit from "./partials/ExchangeCircuitPartial.vue";

const props = defineProps<TooltipComponentContext<MimicComponentType.ShorePowerConverter>>();

const { actions, labels, items } = useTranslations();

const { currentRoute } = useRouter();
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <ShorePowerConverterInstance v-bind="props" />
      </NoopTooltipProvider>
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

      <TooltipListHeader>
        {{ labels("heatGeneration") }}
      </TooltipListHeader>
      <Circuit
        :source="sensors.heatTransfer"
        heat-label="heatGeneration"
      />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <SensorValue
        v-if="source"
        :source="source"
        field="anyActive"
      >
        <Partials.ListItem no-source>
          {{ items("state") }}
          <template #value>
            <FieldRenderer.HeatPumpMode />
          </template>
        </Partials.ListItem>
      </SensorValue>

      <SensorValue
        :source="source"
        field="totalPower"
      >
        <Partials.ListItem no-source>
          {{ items("power") }}
          <template #value>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="maxEsiIgbtMaxTemperature"
      >
        <Partials.ListItem no-source>
          {{ items("internalTemperature") }}
          <template #value>
            <FieldRenderer.Temperature />
          </template>
        </Partials.ListItem>
      </SensorValue>
    </TooltipList>
  </MimicTooltip>
</template>
