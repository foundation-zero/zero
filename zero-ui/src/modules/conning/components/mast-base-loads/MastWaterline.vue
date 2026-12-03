<script setup lang="ts">
import { MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";

/** The waterline the load arrows point at, from `from` to `to`. */
const props = defineProps<{ from: number; to: number }>();
</script>

<template>
  <line
    :x1="props.from"
    :x2="props.to"
    :y1="loads.waterline"
    :y2="loads.waterline"
    stroke-width="2"
    class="stroke-brand-dull"
  />
</template>
