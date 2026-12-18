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
import FlowControlValveInstance from "../instances/FlowControlValveInstance.vue";
import ControlValueForm from "../providers/ControlValueForm.vue";
import { componentControllers } from "./controllers.utils";
import * as Partials from "./partials";
const props = defineProps<TooltipComponentContext<MimicComponentType.FlowControlValve>>();

const controllers = computed(() =>
  componentControllers([props.source, ...Object.values(props.controls)]),
);

const { labels, items, sources } = useTranslations();
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <FlowControlValveInstance v-bind="props" />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ tooltip?.yardTag }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <Partials.ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        :device="tooltip?.technicalName"
        type="valves"
        field="position_rel"
      />
      <Partials.ManualControl />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("input") }}</TooltipListHeader>
      <ControlValueForm :source="controls.valve">
        <Partials.EditableListItem>
          {{ items("setpoint") }}
          <template #sourceName>
            {{ sources("this") }}
          </template>
        </Partials.EditableListItem>
        <Partials.SubmitButton />
      </ControlValueForm>
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("output") }}</TooltipListHeader>
      <Partials.ValvePosition :valve="source" />
    </TooltipList>

    <TooltipList v-if="controllers.length > 0">
      <TooltipListHeader>
        {{ labels("controls") }}
        <TooltipListItemAction>{{ labels("viewControls") }}</TooltipListItemAction>
      </TooltipListHeader>
      <Partials.PIDController
        v-for="controller in controllers"
        :key="controller.controller.join()"
        v-bind="controller"
      />
    </TooltipList>
  </MimicTooltip>
</template>
