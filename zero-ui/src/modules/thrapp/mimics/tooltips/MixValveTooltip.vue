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
import { FieldEditor } from "../editors";
import MixValveInstance from "../instances/MixValveInstance.vue";
import { ControlValueForm } from "../providers";
import { FieldRenderer } from "../renderers";
import { componentControllers } from "./controllers.utils";
import * as Partials from "./partials";
import ComponentInfo from "./partials/ComponentInfo.vue";
import ManualControl from "./partials/ManualControl.vue";
import SubmitControlForm from "./partials/SubmitControlForm.vue";
const props = defineProps<TooltipComponentContext<MimicComponentType.MixValve>>();

const controllers = computed(() =>
  componentControllers([props.source, ...Object.values(props.controls)]),
);

const { labels, items, sources } = useTranslations();
</script>

<template>
  <MimicTooltip>
    <div class="flex items-center gap-2">
      <NoopTooltipProvider>
        <MixValveInstance v-bind="props" />
      </NoopTooltipProvider>
      <YardTag class="text-sm">{{ tooltip?.yardTag }}</YardTag>
    </div>

    <TooltipList class="border-b-0">
      <ComponentInfo :tooltip="tooltip" />
      <SensorGraph
        :device="tooltip?.technicalName"
        type="valves"
        field="position_rel"
      />
      <ManualControl />
    </TooltipList>

    <TooltipList>
      <TooltipListHeader>{{ labels("input") }}</TooltipListHeader>
      <ControlValueForm :source="controls.valve">
        <Partials.EditableListItem
          :renderer="FieldRenderer.Percentage"
          :editor="FieldEditor.Percentage"
        >
          {{ items("setpoint") }}
          <template #sourceName>
            {{ sources("this") }}
          </template>
        </Partials.EditableListItem>
        <SubmitControlForm />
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
