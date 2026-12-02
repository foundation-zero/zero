<script setup lang="ts">
import { getTooltipContext } from "@/modules/thrapp/components/tooltip";
import { ModuleField } from "../../providers";
import { FieldRenderer } from "../../renderers";
import * as Partials from "./";

const props = defineProps<{
  converters: ModuleField[];
  /** What tells the converters apart: converters that share a yard tag show their technical name. */
  label: "yardTag" | "technicalName";
}>();

defineSlots<{
  /** The whole value cell, for a badge. */
  value?(props: { source: ModuleField; index: number }): unknown;
  /** The value inside the cell, for a number. */
  renderer?(props: { source: ModuleField; index: number }): unknown;
}>();

const { findTooltipContext } = getTooltipContext();
// Each converter's name and yard tag or technical name, from its own tile's tooltip.
const tooltips = props.converters.map((converter) => findTooltipContext(converter)[0]?.tooltip);
</script>

<template>
  <Partials.ListItem
    v-for="(converter, index) in converters"
    :key="converter[2]"
    size="sm"
  >
    {{ tooltips[index]?.title }}
    <template #source>
      <FieldRenderer.Source no-link>{{ tooltips[index]?.[label] }}</FieldRenderer.Source>
    </template>
    <template
      v-if="$slots.value"
      #value
    >
      <slot
        name="value"
        :source="converter"
        :index="index"
      />
    </template>
    <template
      v-else
      #renderer
    >
      <slot
        name="renderer"
        :source="converter"
        :index="index"
      />
    </template>
  </Partials.ListItem>
</template>
