<script setup lang="ts">
import type { HullShape } from "./ship-power.types";
/** A deckhouse or cockpit seen from above, its top left corner at `x`, `y`. */
const props = defineProps<HullShape>();
</script>

<template>
  <path
    :d="props.path"
    :transform="`translate(${props.x} ${props.y})`"
    stroke-width="0.307252"
    class="fill-background stroke-brand-dull"
  />
</template>
