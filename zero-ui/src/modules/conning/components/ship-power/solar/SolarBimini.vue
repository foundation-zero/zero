<script setup lang="ts">
import { toRef, useId } from "vue";
import { SOLAR_PANEL as panel } from "./solar.consts";
import { provideSolarBiminiContext } from "./solar.utils";

/**
 * A bimini seen from above, its top left corner at `x`, `y`: its outline over the solar panels
 * that cover it, laid as `panels` says. Put a `SolarArrayPanels` inside for each array on it, and
 * draw it over the hull.
 */
const props = defineProps<{ x: number; y: number; width: number; path: string; panels: string }>();

const panelsId = useId();
provideSolarBiminiContext({
  path: toRef(props, "path"),
  width: toRef(props, "width"),
  panelsId,
});
</script>

<template>
  <g :transform="`translate(${props.x} ${props.y})`">
    <pattern
      :id="panelsId"
      patternUnits="userSpaceOnUse"
      :patternTransform="props.panels"
      preserveAspectRatio="none"
      :viewBox="`0 0 ${panel.width} ${panel.height}`"
      width="1"
      height="1"
    >
      <rect
        :x="panel.panel.inset"
        :y="panel.panel.inset"
        :width="panel.panel.width"
        :height="panel.panel.height"
        :stroke-width="panel.panel.stroke"
        class="fill-attention stroke-brand-dull"
      />
      <path
        :d="panel.heat.path"
        :stroke-width="panel.heat.width"
        opacity="0.5"
        class="stroke-flows-heat-medium fill-none"
      />
      <g
        :stroke-width="panel.cells.width"
        opacity="0.75"
        class="stroke-border-subtle"
      >
        <line
          v-for="row in panel.cells.rows"
          :key="`row-${row}`"
          :x1="panel.cells.from"
          :x2="panel.width - panel.cells.from"
          :y1="row"
          :y2="row"
        />
        <line
          v-for="column in panel.cells.columns"
          :key="`column-${column}`"
          :x1="column"
          :x2="column"
          :y1="panel.cells.from"
          :y2="panel.height - panel.cells.from"
        />
      </g>
    </pattern>
    <slot />
    <path
      :d="props.path"
      stroke-width="0.972744"
      class="stroke-brand fill-none"
    />
  </g>
</template>
