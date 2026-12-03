<script setup lang="ts">
import type { HullShape } from "./ship-power.types";
import { useId } from "vue";

/** A hatch seen from above, hatched across, its top left corner at `x`, `y`. */
const props = defineProps<HullShape>();

const hatchingId = useId();
</script>

<template>
  <g :transform="`translate(${props.x} ${props.y})`">
    <pattern
      :id="hatchingId"
      patternUnits="userSpaceOnUse"
      patternTransform="rotate(-90) scale(4.916)"
      viewBox="0 0 8 8"
      width="1"
      height="1"
    >
      <path
        d="M8 0L0 8V4.5L4.5 0H8ZM12 4L4 12V8.5L8.5 4H12Z"
        class="fill-dull"
      />
    </pattern>
    <path
      :d="props.path"
      class="fill-muted"
    />
    <path
      :d="props.path"
      :fill="`url(#${hatchingId})`"
      stroke-width="0.614504"
      class="stroke-border"
    />
  </g>
</template>
