<script setup lang="ts">
import { formatNumber, NumberFormatter } from "@/modules/common/lib/numbers";
import { tScoped } from "@/modules/common/lib/utils";
import { FieldEditor } from "@/modules/thrapp/mimics/editors";
import { ModuleField, ParameterValueForm } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import * as Parameters from "..";

const quantities = tScoped("quantities");
const units = tScoped("units");

const props = defineProps<{
  source: ModuleField<ParametersType.Temperature | ParametersType.dT>;
}>();

const isDelta = computed(() => props.source[0] === ParametersType.dT);
const formatDelta: NumberFormatter = (value, locale) =>
  `${formatNumber.default(value, locale)} ${units("kelvin")}`;
</script>

<template>
  <ParameterValueForm :source="source">
    <Parameters.ListItem
      multiline
      :source="source"
    >
      <Parameters.ListItemTitle>
        <slot />
        <Parameters.ListItemInfo :source="source" />
      </Parameters.ListItemTitle>
      <Parameters.Quantity>
        {{ isDelta ? quantities("temperatureDifference") : quantities("temperature") }}
        <Parameters.Unit>{{ isDelta ? units("kelvin") : units("celsius") }}</Parameters.Unit>
      </Parameters.Quantity>
      <FieldEditor.Temperature :delta="isDelta">
        <FieldRenderer.Temperature :format="isDelta ? formatDelta : undefined" />
      </FieldEditor.Temperature>
    </Parameters.ListItem>
  </ParameterValueForm>
</template>
