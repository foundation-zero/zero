<script setup lang="ts">
import { computed } from "vue";
import { useTranslations } from ".";
import {
  MimicTooltip,
  NoopTooltipProvider,
  TooltipComponentContext,
} from "../../components/tooltip";
import {
  TooltipList,
  TooltipListHeader,
  TooltipListItemAction,
} from "../../components/tooltip-list";
import { MimicComponentType } from "../../types";
import { SensorGraph } from "../components/sensor-graph";
import { YardTag } from "../components/yard-tag";
import PumpInstance from "../instances/PumpInstance.vue";
import { ControlValue, ControlValueForm, SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";
import { componentControllers } from "./controllers.utils";
import * as Partials from "./partials";
import ComponentInfo from "./partials/ComponentInfo.vue";
import ManualControl from "./partials/ManualControl.vue";
import SubmitControlForm from "./partials/SubmitControlForm.vue";
const props = defineProps<TooltipComponentContext<MimicComponentType.Pump>>();

const controllers = computed(() =>
  componentControllers([props.source, ...Object.values(props.controls)]),
);

const { labels, actions, items, t } = useTranslations();
const tController = (fieldName: string) => t(`thrapp.parameters.pid.${fieldName}.title`);
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <PumpInstance v-bind="props" />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ tooltip?.yardTag }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        :device="tooltip?.technicalName"
        type="pumps"
        field="cc_duty_point"
      />
      <ManualControl />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("input") }}</TooltipListHeader>
      <ControlValueForm :source="controls.pump">
        <ControlValue
          :source="controls.pump"
          field="dutypoint"
        >
          <Partials.EditableListItem :no-source="controllers.length === 0">
            {{ items("relativeDutyPoint") }}
            <template #source>
              <FieldRenderer.Source
                :source="controllers[0]?.controller"
                :t="tController"
              />
            </template>
          </Partials.EditableListItem>
        </ControlValue>
        <ControlValue
          :source="controls.pump"
          field="on"
        >
          <Partials.EditableListItem :no-source="controllers.length === 0">
            {{ items("onOff") }}
            <template #source>
              <FieldRenderer.Source
                :source="controllers[0]?.controller"
                :t="tController"
              />
            </template>
          </Partials.EditableListItem>
        </ControlValue>
        <SubmitControlForm />
      </ControlValueForm>
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <SensorValue
        :source="source"
        field="pressure"
      >
        <Partials.ListItem no-source>
          {{ items("pressure") }}
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="flow"
      >
        <Partials.ListItem no-source>
          {{ items("flow") }}
        </Partials.ListItem>
      </SensorValue>

      <SensorValue
        :source="source"
        field="energyConsumption"
      >
        <Partials.ListItem no-source>
          {{ items("energyConsumption") }}
          <template #renderer>
            <FieldRenderer.Energy />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="powerInput"
      >
        <Partials.ListItem no-source>
          {{ items("powerInput") }}
          <template #renderer>
            <FieldRenderer.Power />
          </template>
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="speed"
      >
        <Partials.ListItem no-source>
          {{ items("speed") }}
        </Partials.ListItem>
      </SensorValue>
      <SensorValue
        :source="source"
        field="opTime"
      >
        <Partials.ListItem no-source>
          {{ items("operationTime") }}
        </Partials.ListItem>
      </SensorValue>
    </TooltipList>

    <TooltipList v-if="controllers.length > 0">
      <TooltipListHeader>
        {{ labels("controls") }}
        <TooltipListItemAction>{{ actions("viewControls") }}</TooltipListItemAction>
      </TooltipListHeader>
      <Partials.PIDController
        v-for="controller in controllers"
        :key="controller.controller.join()"
        v-bind="controller"
      />
    </TooltipList>
  </MimicTooltip>
</template>
