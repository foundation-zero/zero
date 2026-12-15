<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { FieldEditor } from "@/modules/thrapp/mimics/editors";
import { ModuleField, ParameterValueForm } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "..";

const quantities = tScoped("quantities");
const units = tScoped("units");

defineProps<{ source: ModuleField<ParametersType.dT> }>();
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
        <Parameters.Unit>{{ units("celsius") }}</Parameters.Unit>
      </Parameters.Quantity>
      <FieldEditor.TemperatureDifference>
        <FieldRenderer.DeltaT />
      </FieldEditor.TemperatureDifference>
    </Parameters.ListItem>
  </ParameterValueForm>
</template>
