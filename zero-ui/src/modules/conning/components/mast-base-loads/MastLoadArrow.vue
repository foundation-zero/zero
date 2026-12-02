<script setup lang="ts">
import { MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";
import { getArrowHeadPoints } from "./mast-base-loads.utils";

/**
 * A mast's load: an arrow at `x` from the masthead's height (`top`) down to the waterline, with a
 * dashed line at the masthead's height from `line.from` to `line.to`.
 */
const props = defineProps<{ x: number; top: number; line: { from: number; to: number } }>();
</script>

<template>
  <g>
    <line
      :x1="props.line.from"
      :x2="props.line.to"
      :y1="props.top"
      :y2="props.top"
      stroke-width="0.5"
      stroke-dasharray="4 4"
      class="stroke-disabled-foreground"
    />
    <line
      :x1="props.x"
      :x2="props.x"
      :y1="props.top"
      :y2="loads.waterline - loads.arrowHead.length"
      stroke-width="1.5"
      class="stroke-brand-dull"
    />
    <polygon
      :points="getArrowHeadPoints(props.x)"
      class="fill-brand-dull stroke-none"
    />
  </g>
</template>
