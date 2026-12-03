<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { LEVEL_BAR_SCALES } from "../../level-bar";
import { getThrusterLevel, injectThrusterDialContext } from "./thruster.utils";

/**
 * The fill of a thruster's disc, rising from the bottom with the power of the `SensorValue` around
 * it, used or regenerated, as a share of `maxPower`. Put it in a `ThrusterDialDisc`.
 */
const props = defineProps<{ maxPower: number }>();

const { tone } = injectThrusterDialContext();
const power = getFieldValue<number>();
const level = computed(() => getThrusterLevel(power.value, props.maxPower));
</script>

<template>
  <div
    class="absolute inset-x-0 bottom-0 bg-linear-to-t transition-[height] duration-1000 ease-out motion-reduce:transition-none"
    :class="LEVEL_BAR_SCALES[tone.scale].fill"
    :style="{ height: `${level * 100}%` }"
  />
</template>
