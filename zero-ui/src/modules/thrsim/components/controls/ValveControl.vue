<script setup lang="ts">
import { Button } from "@/components/ui/button";
import {
  NumberField,
  NumberFieldContent,
  NumberFieldDecrement,
  NumberFieldIncrement,
  NumberFieldInput,
} from "@/components/ui/number-field";
import { ControlledModule } from "@/modules/thrapp/lib/consts";
import { ValveControl } from "@/modules/thrapp/types/thrs";
import { controlForm } from "@/modules/thrsim/stores/thrs";
import { toUpperCamelCase } from "@common/lib/utils";
import { RiLoader2Line, RiSendPlaneLine } from "@remixicon/vue";
import { toRef } from "vue";
import { useI18n } from "vue-i18n";

const props = defineProps<{
  values: ValveControl;
  componentName: string;
  yardTag: string;
  valveType: string;
  module: ControlledModule;
}>();

const controlValues = toRef(props, "values");

const { submit, isSubmitting, error, setpoint } = controlForm(
  props.module,
  props.componentName,
  controlValues,
  ["setpoint"],
);

const { t } = useI18n();
</script>
<template>
  <div class="flex flex-col rounded-md border bg-background p-4 shadow-md">
    <h3 class="overflow-hidden font-semibold text-ellipsis whitespace-nowrap capitalize">
      {{ toUpperCamelCase(componentName) }}
    </h3>
    <p class="text-xs text-muted-foreground">{{ yardTag }} / {{ valveType }}</p>
    <div class="mt-6 grid gap-1.5">
      <header class="text-2xs tracking-wide uppercase">{{ t("thrs.labels.setpoint") }}</header>
      <div class="flex items-center gap-2">
        <NumberField
          v-model="setpoint.value.value"
          class="grow"
          :step="0.1"
          :min="0"
          :max="1"
        >
          <NumberFieldContent>
            <NumberFieldDecrement />
            <NumberFieldInput />
            <NumberFieldIncrement />
          </NumberFieldContent>
        </NumberField>

        <Button
          :disabled="isSubmitting || !setpoint.isDirty.value"
          @click="submit"
        >
          <RiLoader2Line
            v-if="isSubmitting"
            class="animate-spin"
          />
          <RiSendPlaneLine v-else />
        </Button>
      </div>
    </div>
    <div
      v-if="error"
      class="mt-3 text-destructive"
    >
      {{ error }}
    </div>
  </div>
</template>
