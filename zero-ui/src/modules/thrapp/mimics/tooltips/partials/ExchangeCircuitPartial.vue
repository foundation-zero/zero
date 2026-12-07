<script setup lang="ts">
import { SimpleInfoTooltip } from "@/modules/common/components/info-tooltip";
import { formatNumber } from "@/modules/common/lib/utils";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { useTranslations } from "..";
import { ModuleField, SensorValue } from "../../providers";
import { FieldRenderer } from "../../renderers";
import * as Partials from "./";

const { items, sources, units } = useTranslations();

// Fixed values: the DHW circuits use fresh water, all other circuits a 20% glycol mix.
const HEAT_CAPACITY = {
  freshWater: 4.18,
  glycolMix: 3.95,
} as const;

const props = withDefaults(
  defineProps<{
    source: ModuleField<SensorComponentType.HeatTransferDevice>;
    heatExchange?: boolean;
    // A heat source generates the heat it gives to the circuit; other devices exchange it.
    heatLabel?: "heatExchange" | "heatGeneration";
    inverted?: boolean;
    showFlow?: boolean;
    /** Explains the heat in its info tooltip, instead of the formula of `heatLabel`. */
    heatDescription?: string;
  }>(),
  {
    heatExchange: true,
    heatLabel: "heatExchange",
    inverted: false,
    showFlow: true,
    heatDescription: undefined,
  },
);

const medium = computed(() =>
  props.source[1] === "dhw" ||
  (props.source[1] === "pcm" &&
    ["pcmFreshwaterHeat", "pcmHeatModule1Freshwater"].includes(props.source[2]))
    ? "freshWater"
    : "glycolMix",
);
</script>

<template>
  <SensorValue
    v-if="heatExchange"
    :source="source"
    field="heat"
  >
    <Partials.ListItem>
      {{ items(heatLabel) }}
      <template #source>
        <FieldRenderer.Source no-link>{{ sources("calculated") }}</FieldRenderer.Source>
        <SimpleInfoTooltip :description="heatDescription ?? heatLabel" />
      </template>
    </Partials.ListItem>
  </SensorValue>

  <SensorValue
    :source="source"
    field="deltaT"
  >
    <Partials.ListItem no-source>
      {{ items("deltaTemperature") }}
    </Partials.ListItem>
  </SensorValue>
  <SensorValue
    :source="source"
    :field="inverted ? 'temperatureReturn' : 'temperatureSupply'"
  >
    <Partials.ListItem size="sm">
      {{ items("incomingTemperature") }}
      <template #source>
        <FieldRenderer.Source api-only />
      </template>
    </Partials.ListItem>
  </SensorValue>
  <SensorValue
    :source="source"
    :field="inverted ? 'temperatureSupply' : 'temperatureReturn'"
  >
    <Partials.ListItem size="sm">
      {{ items("outgoingTemperature") }}
      <template #source>
        <FieldRenderer.Source api-only />
      </template>
    </Partials.ListItem>
  </SensorValue>
  <SensorValue
    v-if="showFlow"
    :source="source"
    field="flow"
  >
    <Partials.ListItem>
      {{ items("flow") }}
      <template #source>
        <FieldRenderer.Source api-only />
      </template>
    </Partials.ListItem>
  </SensorValue>

  <Partials.ListItem>
    {{ items("heatCapacity") }}
    <template #source>
      <FieldRenderer.Source no-link>{{ sources(medium) }}</FieldRenderer.Source>
    </template>
    <template #renderer>
      <FieldRenderer.Number
        class="gap-1"
        :value="HEAT_CAPACITY[medium]"
        :format="formatNumber(2)"
        :unit="units('heatCapacity')"
      />
    </template>
  </Partials.ListItem>
</template>
