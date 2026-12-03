<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { THRUSTER_INVERTER as symbol } from "./thruster.consts";
import type { ThrusterInverterPlace } from "./thruster.types";

/**
 * A thruster's DC/AC inverter on the ring, its top left corner at `x`, `y`, outlined in lime while
 * it runs. Reads whether it runs from the `SensorValue` around it. One to starboard is mirrored.
 */
const props = defineProps<Pick<ThrusterInverterPlace, "x" | "y" | "side">>();

const active = getFieldValue<boolean>();
const state = computed(() => (active.value === true ? "active" : "idle"));

const scale = { x: symbol.width / symbol.viewBox, y: symbol.height / symbol.viewBox };
const transform = computed(() =>
  props.side === "port"
    ? `translate(${props.x} ${props.y}) scale(${scale.x} ${scale.y})`
    : `translate(${props.x + symbol.width} ${props.y}) scale(${-scale.x} ${scale.y})`,
);
</script>

<template>
  <g
    :transform="transform"
    :data-state="state"
    class="stroke-muted-foreground data-[state=active]:stroke-attention"
  >
    <rect
      :x="symbol.box.x"
      :y="symbol.box.y"
      :width="symbol.box.size"
      :height="symbol.box.size"
      class="fill-background"
    />
    <path :d="symbol.diagonal" />
    <g
      class="stroke-brand"
      stroke-width="2"
      fill="none"
    >
      <path
        v-for="(line, index) in symbol.dc"
        :key="index"
        :d="line"
        stroke-linejoin="round"
      />
      <path :d="symbol.ac" />
    </g>
  </g>
</template>
