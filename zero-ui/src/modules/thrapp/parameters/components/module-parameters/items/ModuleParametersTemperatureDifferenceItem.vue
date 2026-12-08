<script setup lang="ts">
import { formatNumber, NumberFormatter } from "@/modules/common/lib/numbers";
import { tScoped } from "@/modules/common/lib/utils";
import { FieldEditor } from "@/modules/thrapp/mimics/editors";
import { ModuleField, ParameterValueForm } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "..";

const quantities = tScoped("quantities");
const units = tScoped("units");

defineProps<{ source: ModuleField<ParametersType.dT> }>();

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
        {{ quantities("temperatureDifference") }}
        <Parameters.Unit>{{ units("kelvin") }}</Parameters.Unit>
      </Parameters.Quantity>
      <FieldEditor.TemperatureDifference>
        <FieldRenderer.DeltaT :format="formatDelta" />
      </FieldEditor.TemperatureDifference>
    </Parameters.ListItem>
  </ParameterValueForm>
</template>
