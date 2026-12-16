<script setup lang="ts">
import { formatNumber, isDefined } from "@/modules/common/lib/utils";
import { computed } from "vue";
import { useTranslations } from ".";
import {
  MimicTooltip,
  NoopTooltipProvider,
  TooltipComponentContext,
} from "../../components/tooltip";
import { TooltipList, TooltipListHeader } from "../../components/tooltip-list";
import { MimicComponentType } from "../../types";
import { HEAT_PUMP_ACTIVE_ERROR_BITS, HEAT_PUMP_STATUS_BITS } from "../components/heat-pump";
import { SensorGraph } from "../components/sensor-graph";
import { YardTag } from "../components/yard-tag";
import HeatPumpInstance from "../instances/HeatPumpInstance.vue";
import { ControlValue, ControlValueForm, getMimicDataProvider, SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import { componentControllers } from "./controllers.utils";
import * as Partials from "./partials";
import SubmitControlForm from "./partials/SubmitControlForm.vue";
const { items, labels, units } = useTranslations();

const props = defineProps<TooltipComponentContext<MimicComponentType.HeatPump>>();

const controllers = computed(() =>
  componentControllers([props.source, ...Object.values(props.controls)]),
);

const { getSensorValue } = getMimicDataProvider();
const heatPump = getSensorValue(props.source);
const globallyOn = computed(() => {
  const systemDisabled = heatPump.value?.systemDisabled.value;
  return isDefined(systemDisabled) ? systemDisabled === 0 : undefined;
});
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <HeatPumpInstance
          v-bind="props"
          force-height
        />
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
      <Partials.ManualControl />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("input") }}</TooltipListHeader>
      <ControlValueForm :source="controls.heatpump">
        <ControlValue
          :source="controls.heatpump"
          field="on"
        >
          <Partials.EditableListItem no-source>
            {{ items("onOff") }}
          </Partials.EditableListItem>
        </ControlValue>
        <ControlValue
          :source="controls.heatpump"
          field="temperatureSetpoint"
        >
          <Partials.EditableListItem :source="parameters.temperatureSetpoint">
            {{ items("temperature") }}
          </Partials.EditableListItem>
        </ControlValue>

        <SubmitControlForm />
      </ControlValueForm>
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <Partials.ListItem
        v-if="globallyOn !== undefined"
        no-source
      >
        {{ items("globalOnOff") }}
        <template #renderer>
          <FieldRenderer.OnOff :value="globallyOn" />
        </template>
      </Partials.ListItem>
      <SensorValue
        :source="source"
        field="temperature"
      >
        <Partials.ListItem no-source>
          {{ items("waterTemperature") }}
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="compressorPower"
      >
        <Partials.ListItem no-source>
          {{ items("compressorPower") }}
          <template #renderer>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="compressorCurrent"
      >
        <Partials.ListItem no-source>
          {{ items("compressorCurrent") }}
          <template #renderer>
            <FieldRenderer.Current :format="formatNumber.default" />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="compressorSpeed"
      >
        <Partials.ListItem no-source>
          {{ items("compressorSpeed") }}
          <template #renderer>
            <FieldRenderer.Number
              :format="formatNumber.default"
              :unit="units('percent')"
            />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="waterPumpSpeed"
      >
        <Partials.ListItem no-source>
          {{ items("waterPumpSpeed") }}
          <template #renderer>
            <FieldRenderer.Number
              :format="formatNumber.default"
              :unit="units('percent')"
            />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="status"
      >
        <Partials.ListItem no-source>
          {{ items("communicationStatus") }}
          <template #renderer>
            <FieldRenderer.BitField :names="HEAT_PUMP_STATUS_BITS" />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="activeError"
      >
        <Partials.ListItem no-source>
          {{ items("activeError") }}
          <template #renderer>
            <FieldRenderer.BitField :names="HEAT_PUMP_ACTIVE_ERROR_BITS" />
          </template>
        </Partials.ListItem>
      </SensorValue>
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("heatGeneration") }}</TooltipListHeader>
      <Partials.ExchangeCircuit
        :source="sensors.heatTransfer"
        heat-label="heatGeneration"
      />
    </TooltipList>

    <TooltipList v-if="controllers.length > 0">
      <TooltipListHeader>{{ labels("controls") }}</TooltipListHeader>
      <Partials.PIDController
        v-for="controller in controllers"
        :key="controller.controller.join()"
        v-bind="controller"
      />
    </TooltipList>
  </MimicTooltip>
</template>
