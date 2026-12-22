<script setup lang="ts">
import { FieldEditor } from "@/modules/thrapp/mimics/editors";
import { ModuleField, ParameterValueForm } from "@/modules/thrapp/mimics/providers";
import { ParametersType } from "@/modules/thrapp/types/thrs";
import * as Parameters from "..";
import ModuleParametersChoice from "../ModuleParametersChoice.vue";

defineProps<{
  source: ModuleField<ParametersType.Enabled>;
  offLabel: string;
  onLabel: string;
}>();
defineEmits<{ shown: [enabled: boolean | undefined] }>();
</script>

<template>
  <ParameterValueForm :source="source">
    <Parameters.ListItem
      :source="source"
      multiline
    >
      <Parameters.ListItemTitle>
        <slot />
        <Parameters.ListItemInfo :source="source" />
        <FieldEditor.PendingIndicator />
      </Parameters.ListItemTitle>
      <Parameters.ListItemValue class="text-muted-foreground">
        <ModuleParametersChoice
          :off-label="offLabel"
          :on-label="onLabel"
          @shown="$emit('shown', $event)"
        />
      </Parameters.ListItemValue>
    </Parameters.ListItem>
  </ParameterValueForm>
</template>
