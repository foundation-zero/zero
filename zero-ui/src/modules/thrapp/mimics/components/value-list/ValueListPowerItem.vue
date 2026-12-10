<script setup lang="ts">
import { HTMLAttributes } from "vue";
import { FieldRenderer } from "../../renderers";
import ValueListItem from "./ValueListItem.vue";

import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { RiFlashlightLine } from "@remixicon/vue";
import { ModuleField } from "../../providers";
import SensorValue from "../../providers/SensorValue.vue";
const props = defineProps<{
  value?: number;
  source: ModuleField<
    | SensorComponentType.Pvt
    | SensorComponentType.Thruster
    | SensorComponentType.PropulsionDrive
    | SensorComponentType.Ugrid
    | SensorComponentType.Brightloop
    | SensorComponentType.ShorePowerConverter
    | SensorComponentType.BrightloopGroup
    | SensorComponentType.UgridGroup
    | SensorComponentType.ShorePowerGroup
  >;
  class?: HTMLAttributes["class"];
}>();
</script>

<template>
  <SensorValue :source="source">
    <ValueListItem :class="props.class">
      <span class="flex items-center gap-0.5">
        <RiFlashlightLine class="size-3.5 text-constructive" />
      </span>
      <span class="font-medium text-foreground">
        <FieldRenderer.Power />
      </span>
    </ValueListItem>
  </SensorValue>
</template>
