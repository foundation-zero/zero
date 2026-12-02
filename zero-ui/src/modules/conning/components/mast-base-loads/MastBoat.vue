<script setup lang="ts">
import { MAST_BOAT as boat } from "./mast-base-loads.consts";

/** The boat from the side with its masts and rigging, its top left corner at (`x`, `y`). */
const props = defineProps<{ x: number; y: number }>();
</script>

<template>
  <g
    :transform="`translate(${props.x} ${props.y})`"
    stroke-linejoin="round"
    class="fill-none"
  >
    <path
      v-for="(stroke, index) in boat.strokes"
      :key="index"
      :d="stroke.path"
      :stroke-width="stroke.width"
      class="stroke-brand"
    />
    <path
      :d="boat.spreaders"
      class="fill-brand stroke-none"
    />
    <path
      :d="boat.hull.path"
      :stroke-width="boat.hull.width"
      class="fill-dull stroke-brand"
    />
  </g>
</template>
