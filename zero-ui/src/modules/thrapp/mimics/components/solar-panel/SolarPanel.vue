<script setup lang="ts">
import { computed } from "vue";
import {
  SOLAR_PANEL_DIMENSIONS,
  SOLAR_PANEL_GRID,
  SOLAR_PANEL_HEAT_PIPE,
  SolarPanelOrientation,
  SolarPanelProps,
  SolarPanelSize,
} from ".";
import { HeatingState, type HeatingLevel } from "..";

const props = withDefaults(
  defineProps<SolarPanelProps & { x?: number | string; y?: number | string }>(),
  {
    size: () => SolarPanelSize.Large,
    orientation: () => SolarPanelOrientation.Portrait,
    x: 0,
    y: 0,
    level: undefined,
    grid: true,
    pipes: true,
    width: undefined,
    height: undefined,
  },
);

const OVERLAY_FILL: Record<HeatingLevel, string> = {
  [HeatingState.HeatingLow]: "fill-heating-low",
  [HeatingState.HeatingMedium]: "fill-heating-medium",
  [HeatingState.HeatingHigh]: "fill-heating-high",
};

const PIPE_STROKE: Record<HeatingLevel, string> = {
  [HeatingState.HeatingLow]: "stroke-flows-heat-low",
  [HeatingState.HeatingMedium]: "stroke-flows-heat-medium",
  [HeatingState.HeatingHigh]: "stroke-flows-heat-high",
};

const dimensions = computed(() => SOLAR_PANEL_DIMENSIONS[props.size]);
const cells = computed(() => SOLAR_PANEL_GRID[props.size]);
const pipe = computed(() => SOLAR_PANEL_HEAT_PIPE[props.size]);
const isLandscape = computed(() => props.orientation === SolarPanelOrientation.Landscape);
// The panel's own box; the rendered size may stretch it, e.g. on the larger owners bimini.
const box = computed(() =>
  isLandscape.value
    ? { width: dimensions.value.height, height: dimensions.value.width }
    : dimensions.value,
);

// The panel is drawn in portrait and rotated a quarter turn clockwise for landscape.
const transform = computed(() =>
  isLandscape.value ? `translate(${dimensions.value.height} 0) rotate(90)` : undefined,
);
</script>

<template>
  <svg
    :x="x"
    :y="y"
    :width="width ?? box.width"
    :height="height ?? box.height"
    :viewBox="`0 0 ${box.width} ${box.height}`"
    preserveAspectRatio="none"
    overflow="visible"
    data-slot="solar-panel"
  >
    <g :transform="transform">
      <rect
        x="0.25"
        y="0.25"
        :width="dimensions.width - 0.5"
        :height="dimensions.height - 0.5"
        class="fill-background-muted stroke-attention"
        stroke-width="0.5"
      />
      <rect
        v-if="level"
        x="0.25"
        y="0.25"
        :width="dimensions.width - 0.5"
        :height="dimensions.height - 0.5"
        :class="OVERLAY_FILL[level]"
        class="stroke-attention transition-colors duration-5000"
        stroke-width="0.5"
        opacity="0.75"
        data-slot="solar-panel-overlay"
      />

      <svg
        v-if="pipes"
        v-bind="pipe.box"
        :viewBox="`0 0 ${pipe.viewBox.width} ${pipe.viewBox.height}`"
        preserveAspectRatio="none"
        overflow="visible"
        data-slot="solar-panel-heat-pipe"
      >
        <path
          :d="pipe.d"
          :transform="pipe.transform"
          :class="['fill-none', PIPE_STROKE[level ?? HeatingState.HeatingLow]]"
          stroke-width="0.75"
          opacity="0.5"
        />
      </svg>

      <g
        v-if="grid"
        class="stroke-border-subtle"
        stroke-width="0.4"
        opacity="0.75"
        data-slot="solar-panel-grid"
      >
        <line
          v-for="column in cells.columns"
          :key="`c${column}`"
          :x1="column"
          :x2="column"
          y1="0.5"
          :y2="dimensions.height - 0.5"
        />
        <line
          v-for="row in cells.rows"
          :key="`r${row}`"
          x1="0.5"
          :x2="dimensions.width - 0.5"
          :y1="row"
          :y2="row"
        />
      </g>
    </g>
  </svg>
</template>
