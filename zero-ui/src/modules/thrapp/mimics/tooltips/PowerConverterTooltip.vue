<script setup lang="ts">
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { kebabCase } from "lodash";
import { computed } from "vue";
import { useTranslations } from ".";
import {
  MimicTooltip,
  NoopTooltipProvider,
  TooltipComponentContext,
} from "../../components/tooltip";
import { TooltipList, TooltipListHeader } from "../../components/tooltip-list";
import { MimicComponentType } from "../../types";
import { POWER_CONVERTER_TEMPERATURE_FIELDS } from "../components/power-converter";
import { SensorGraph } from "../components/sensor-graph";
import { YardTag } from "../components/yard-tag";
import { PowerConverterInstance } from "../instances";
import { getMimicDataProvider, ModuleField, SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import * as Partials from "./partials";

const props = defineProps<TooltipComponentContext<MimicComponentType.PowerConverter>>();

const { labels, items } = useTranslations();

// A Brightloop is several converters: its temperature is their max, its power their sum.
const LABELS = {
  [SensorComponentType.Brightloop]: { temperature: "internalTemperatureMax", power: "powerSum" },
  [SensorComponentType.Ugrid]: { temperature: "internalTemperature", power: "power" },
  [SensorComponentType.ShorePowerConverter]: {
    temperature: "internalTemperatureMax",
    power: "acBusActivePower",
  },
} as const;
const labelKeys = LABELS[props.source[0]];
const isShorePowerConverter = props.source[0] === SensorComponentType.ShorePowerConverter;

const { getSensorValue } = getMimicDataProvider();
const converters = props.custom.converters ?? [];
const converterSensors = converters.map((converter) => getSensorValue(converter));
// A converter's internal temperature is the highest of its channel temperatures, as
// thrs-control takes them for the Brightloop's.
const converterTemperatures = computed(() =>
  converterSensors.map(({ value: sensor }) => {
    const temperatures = [
      sensor?.cell01Temperature1,
      sensor?.cell01Temperature2,
      sensor?.cell02Temperature1,
      sensor?.cell02Temperature2,
    ]
      .map((temperature) => temperature?.value)
      .filter((temperature) => typeof temperature === "number");
    return temperatures.length ? Math.max(...temperatures) : undefined;
  }),
);

const SHORE_POWER_CONVERTER_TEMPERATURES = {
  transformerTemperature: "esiTransformerTemperature",
  igbtMinTemperature: "esiIgbtMinTemperature",
  igbtMaxTemperature: "esiIgbtMaxTemperature",
} as const;
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <PowerConverterInstance v-bind="props" />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ tooltip?.yardTag }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <Partials.ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        v-if="sensors.heatTransfer"
        :device="tooltip?.technicalName ? `${tooltip.technicalName}-heat` : undefined"
        type="heat_transfers"
        :field="['heat', 'flow', 'delta_t']"
      />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <SensorValue
        :source="source"
        field="active"
      >
        <Partials.ListItem no-source>
          {{ items("state") }}
          <template #value>
            <FieldRenderer.HeatPumpMode />
          </template>
        </Partials.ListItem>
      </SensorValue>

      <Partials.ExchangeCircuit
        v-if="sensors.heatTransfer"
        :source="sensors.heatTransfer"
        heat-label="heatGeneration"
      />

      <!-- The field fits its source's kind; SensorValue's type can't follow a union of kinds. -->
      <SensorValue
        :source="source"
        :field="POWER_CONVERTER_TEMPERATURE_FIELDS[source[0]] as never"
      >
        <Partials.ListItem no-source>
          {{ items(labelKeys.temperature) }}
          <template #value>
            <FieldRenderer.Temperature />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <Partials.ListItem
        v-for="(converter, index) in converters"
        :key="converter[2]"
        size="sm"
      >
        {{ items("converter", { number: index + 1 }) }}
        <template #source>
          <FieldRenderer.Source no-link>{{ kebabCase(converter[2]) }}</FieldRenderer.Source>
        </template>
        <template #renderer>
          <FieldRenderer.Temperature :value="converterTemperatures[index]" />
        </template>
      </Partials.ListItem>
      <template v-if="isShorePowerConverter">
        <SensorValue
          v-for="(field, label) in SHORE_POWER_CONVERTER_TEMPERATURES"
          :key="field"
          :source="source as ModuleField<SensorComponentType.ShorePowerConverter>"
          :field="field"
        >
          <Partials.ListItem
            size="sm"
            no-source
          >
            {{ items(label) }}
            <template #renderer>
              <FieldRenderer.Temperature />
            </template>
          </Partials.ListItem>
        </SensorValue>
      </template>

      <SensorValue
        :source="source"
        field="power"
      >
        <Partials.ListItem no-source>
          {{ items(labelKeys.power) }}
          <template #value>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        v-for="(converter, index) in converters"
        :key="converter[2]"
        :source="converter"
        field="power"
      >
        <Partials.ListItem size="sm">
          {{ items("converter", { number: index + 1 }) }}
          <template #source>
            <FieldRenderer.Source no-link>{{ kebabCase(converter[2]) }}</FieldRenderer.Source>
          </template>
          <template #renderer>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
    </TooltipList>
  </MimicTooltip>
</template>
