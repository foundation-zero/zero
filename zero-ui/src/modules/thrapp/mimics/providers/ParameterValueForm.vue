<script setup lang="ts" generic="Parameter extends ParametersType">
import { ParametersType } from "@/modules/thrapp/types/thrs";
import {
  getParameterBounds,
  ModuleField,
  provideFieldValueBounds,
  provideFieldValueSource,
} from ".";
import { createParameterFormContext, provideParameterValueForm } from "./forms.parameter";

const props = defineProps<{
  source: ModuleField<Parameter>;
}>();

provideParameterValueForm(createParameterFormContext(props.source));
provideFieldValueSource(props.source);
provideFieldValueBounds(getParameterBounds(props.source));
</script>

<template>
  <slot />
</template>
