<script setup lang="ts">
import { computed } from "vue";
import { SolarPanelStringProps } from ".";
import type { HeatingLevel } from "..";
import { STRING_COLOUR_CLASSES, type StringColour } from "../bimini-view";
import { SolarPanel } from "../solar-panel";

const props = defineProps<
  SolarPanelStringProps & {
    /** Level of all panels of the string on the heat scale of the overlay. */
    level?: HeatingLevel;
    grid?: boolean;
    pipes?: boolean;
    /** Tints the panels of the string, to show it as one group. */
    tinted?: boolean;
    /** Outlines the string in this colour instead of neutrally. */
    outlineColour?: StringColour;
  }
>();

// The box the label is centred in: large enough for the stacked label of the owners bimini.
const LABEL_BOX = { width: 160, height: 60 };
const ONE_ROW_HEIGHT = 14;

const outline = computed(() => [
  props.tinted ? "fill-border-subtle/33" : "fill-transparent",
  props.outlineColour ? STRING_COLOUR_CLASSES[props.outlineColour].outline : "stroke-brand-dull",
]);
</script>

<template>
  <g data-slot="solar-panel-string">
    <SolarPanel
      v-for="panel in panels"
      :key="`${panel.x}-${panel.y}`"
      v-bind="panel"
      :level="level"
      :grid="grid"
      :pipes="pipes"
    />

    <rect
      v-if="'width' in frame"
      :x="frame.x"
      :y="frame.y"
      :width="frame.width"
      :height="frame.height"
      :class="outline"
      :stroke-width="outlineColour ? 2 : 1"
      data-slot="solar-panel-string-outline"
    />
    <path
      v-else
      :d="frame.d"
      :class="outline"
      :stroke-width="outlineColour ? 2 : 1"
      data-slot="solar-panel-string-outline"
    />

    <foreignObject
      v-if="label && $slots.label"
      :x="label.x - LABEL_BOX.width / 2"
      :y="
        label.growUp
          ? label.y + ONE_ROW_HEIGHT / 2 - LABEL_BOX.height
          : label.y - LABEL_BOX.height / 2
      "
      :width="LABEL_BOX.width"
      :height="LABEL_BOX.height"
      :transform="label.vertical ? `rotate(-90 ${label.x} ${label.y})` : undefined"
      class="pointer-events-none"
    >
      <div
        :class="label.growUp ? 'items-end' : 'items-center'"
        class="flex size-full justify-center"
      >
        <slot name="label" />
      </div>
    </foreignObject>
  </g>
</template>
