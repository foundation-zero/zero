<script setup lang="ts">
import { SimpleInfoTooltip } from "@/modules/common/components/info-tooltip";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import * as Partials from ".";
import { useTranslations } from "..";
import { ControllerStateValue, ParameterValue } from "../../providers";
import { FieldRenderer } from "../../renderers";
import { PIDControllerSources } from "../controllers.utils";
const { items, sources } = useTranslations();

const props = withDefaults(
  defineProps<
    Omit<PIDControllerSources, "actuators" | "measurements" | "targets"> &
      Partial<Pick<PIDControllerSources, "actuators" | "measurements" | "targets">>
  >(),
  { actuators: () => [], measurements: () => [], targets: () => [] },
);

const fieldRenderer = computed(() => {
  if (props.type === SensorComponentType.Temperature) {
    return FieldRenderer.Temperature;
  } else {
    return FieldRenderer.FlowRate;
  }
});

const { t } = useI18n();
const tController = (fieldName: string) => t(`thrapp.parameters.pid.${fieldName}.title`);
</script>

<template>
  <slot name="header">
    <ControllerStateValue
      :source="controller"
      field="enabled"
    >
      <Partials.ListItem>
        <template #source>
          <FieldRenderer.Source
            :source="controller"
            class="text-foreground"
            :t="tController"
          />
        </template>
        <template #value>
          <FieldRenderer.HeatPumpMode />
        </template>
      </Partials.ListItem>
    </ControllerStateValue>
  </slot>

  <ControllerStateValue
    :source="controller"
    field="output"
  >
    <Partials.ListItem
      size="sm"
      :renderer="FieldRenderer.Percentage"
      :no-source="actuators.length === 0"
    >
      {{ items("actuator") }}
      <template #source>
        <slot name="actuator">
          <span class="flex min-w-0 flex-wrap gap-x-2.5">
            <FieldRenderer.Source
              v-for="actuator in actuators"
              :key="actuator.join()"
              :source="actuator"
              api-only
            />
          </span>
        </slot>
      </template>
    </Partials.ListItem>
  </ControllerStateValue>

  <ControllerStateValue
    :source="controller"
    field="target"
  >
    <Partials.ListItem
      size="sm"
      :renderer="fieldRenderer"
      :no-source="targets.length === 0"
    >
      {{ items("target") }}
      <template #source>
        <slot name="target">
          <span class="flex min-w-0 flex-wrap gap-x-2.5">
            <FieldRenderer.Source
              v-for="target in targets"
              :key="target.join()"
              :source="target"
            />
          </span>
        </slot>
      </template>
    </Partials.ListItem>
  </ControllerStateValue>

  <ControllerStateValue
    :source="controller"
    field="measurement"
  >
    <Partials.ListItem
      size="sm"
      :renderer="fieldRenderer"
      :no-source="measurements.length === 0"
    >
      {{ items("measurement") }}
      <template #source>
        <slot name="measurement">
          <span class="flex min-w-0 flex-wrap gap-x-2.5">
            <FieldRenderer.Source
              v-for="measurement in measurements"
              :key="measurement.join()"
              :source="measurement"
              api-only
            />
          </span>
        </slot>
      </template>
    </Partials.ListItem>
  </ControllerStateValue>

  <ControllerStateValue
    :source="controller"
    field="error"
  >
    <Partials.ListItem
      size="sm"
      :renderer="fieldRenderer"
    >
      {{ items("error") }}
      <template #source>
        <FieldRenderer.Source no-link>{{ sources("calculated") }}</FieldRenderer.Source>
        <SimpleInfoTooltip description="pidError" />
      </template>
    </Partials.ListItem>
  </ControllerStateValue>

  <ParameterValue
    v-if="outputMinimum"
    :source="outputMinimum"
  >
    <Partials.ListItem
      size="sm"
      :renderer="FieldRenderer.Percentage"
    >
      {{ items("outputMinimum") }}
    </Partials.ListItem>
  </ParameterValue>
</template>
