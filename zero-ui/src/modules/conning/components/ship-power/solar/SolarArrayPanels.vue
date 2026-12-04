<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed, useId } from "vue";
import { getSolarPanelOpacity, injectSolarBiminiContext } from "./solar.utils";
import type { SolarArrayPlace } from "./solar.types";

/**
 * The panels of a solar array on its bimini, the `part` of it the array covers (all of it without
 * one), showing the stronger the more of its `peakPower` the `SensorValue` around it gives. Put it
 * in a `SolarBimini`.
 */
const props = defineProps<Pick<SolarArrayPlace, "peakPower" | "part">>();

const { path, width, panelsId } = injectSolarBiminiContext();
const power = getFieldValue<unknown>();
const opacity = computed(() => getSolarPanelOpacity(power.value, props.peakPower));
const partId = useId();
</script>

<template>
  <g>
    <clipPath
      v-if="props.part"
      :id="partId"
    >
      <rect
        x="0"
        :y="props.part.y"
        :width="width"
        :height="props.part.height"
      />
    </clipPath>
    <path
      :d="path"
      :fill="`url(#${panelsId})`"
      :fill-opacity="opacity"
      :clip-path="props.part ? `url(#${partId})` : undefined"
      class="transition-[fill-opacity] duration-1000 ease-out motion-reduce:transition-none"
    />
  </g>
</template>
