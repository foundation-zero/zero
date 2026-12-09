<script setup lang="ts">
import { sortBy } from "lodash";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { MimicTooltipTrigger, TooltipComponentContext } from "../../components/tooltip";
import { MimicComponentType } from "../../types";
import type { HeatingLevel } from "../components";
import {
  BiminiLayer,
  BiminiOverlay,
  PvtStringField,
  StringColour,
  useBiminiViewContext,
} from "../components/bimini-view";
import type { SolarPanelStringProps } from "../components/solar-panel-string";
import { SolarPanelString } from "../components/solar-panel-string";
import { StringLabel, StringLabelSize } from "../components/string-label";
import { SensorValue } from "../providers";
import { FieldRenderer } from "../renderers";

const props = withDefaults(
  defineProps<
    SolarPanelStringProps &
      TooltipComponentContext<MimicComponentType.PvtString> & {
        field: PvtStringField;
        colour?: StringColour;
        /** Level of the string on the heat scale of the overlay of the bimini view. */
        level?: HeatingLevel;
        labelSize?: StringLabelSize;
      }
  >(),
  { colour: undefined, level: undefined, labelSize: StringLabelSize.Compact },
);

const { t } = useI18n();
const { overlay, isLayerVisible, focusedString } = useBiminiViewContext();

const values = computed(() => isLayerVisible(BiminiLayer.Values));
// Both parts of a split string light up together.
const focused = computed(() => focusedString.value === props.field);
// The dot ties a string's name to the string, once the string's colour is on show.
const dotted = computed(
  () =>
    isLayerVisible(BiminiLayer.Names) &&
    (values.value || isLayerVisible(BiminiLayer.Groups) || focused.value),
);

// The overlay's metric leads, without an overlay the heat the string generates; the others follow
// in this order.
const METRICS = [
  { sensor: "temperatureReturn", renderer: FieldRenderer.Temperature },
  { sensor: "heat", renderer: FieldRenderer.Heat },
  { sensor: "flow", renderer: FieldRenderer.FlowRate },
] as const;
const PRIMARY_METRIC: Record<BiminiOverlay, (typeof METRICS)[number]["sensor"]> = {
  [BiminiOverlay.None]: "heat",
  [BiminiOverlay.Heat]: "heat",
  [BiminiOverlay.Flow]: "flow",
  [BiminiOverlay.Temperature]: "temperatureReturn",
};
const metrics = computed(() => {
  const [primary, ...secondary] = sortBy(
    METRICS,
    ({ sensor }) => sensor !== PRIMARY_METRIC[overlay.value],
  );
  return { primary, secondary };
});

const focus = () => (focusedString.value = props.field);
const blur = () => {
  if (focused.value) {
    focusedString.value = undefined;
  }
};
</script>

<template>
  <MimicTooltipTrigger :data="props">
    <SolarPanelString
      :frame="frame"
      :panels="panels"
      :label="label"
      :level="level"
      :grid="isLayerVisible(BiminiLayer.SolarGrid)"
      :pipes="isLayerVisible(BiminiLayer.HeatPipes)"
      :tinted="isLayerVisible(BiminiLayer.Groups)"
      :outline-colour="focused ? colour : undefined"
      @pointerenter="focus"
      @pointerleave="blur"
    >
      <template
        v-if="isLayerVisible(BiminiLayer.Names) || values"
        #label
      >
        <StringLabel
          :colour="dotted ? colour : undefined"
          :size="labelSize"
        >
          <template
            v-if="isLayerVisible(BiminiLayer.Names)"
            #default
          >
            {{ t("thrapp.mimics.pvt.string", { label: tooltip?.yardTag }) }}
          </template>
          <template
            v-if="values"
            #value
          >
            <!-- Keyed, as a sensor value reads its field once. -->
            <SensorValue
              :key="metrics.primary.sensor"
              :source="source"
              :field="metrics.primary.sensor"
            >
              <component :is="metrics.primary.renderer" />
            </SensorValue>
          </template>
          <template
            v-if="values"
            #secondary
          >
            <template
              v-for="(metric, index) in metrics.secondary"
              :key="metric.sensor"
            >
              <span v-if="index > 0">·</span>
              <SensorValue
                :source="source"
                :field="metric.sensor"
              >
                <component :is="metric.renderer" />
              </SensorValue>
            </template>
          </template>
        </StringLabel>
      </template>
    </SolarPanelString>
  </MimicTooltipTrigger>
</template>
