<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { HELM_STATIONS as stations } from "./helm-stations.consts";

/**
 * The two helm stations on the main bimini, the one in command, as the `SensorValue` around it
 * says ("port" or "starboard"), lit; neither while it isn't known. Draw it over the biminis.
 */
const inCommand = getFieldValue<unknown>();
</script>

<template>
  <g>
    <rect
      :x="stations.x"
      :y="stations.y"
      :width="stations.width"
      :height="stations.height"
      :rx="stations.radius"
      class="fill-background"
    />
    <g
      v-for="{ station, x, y } in stations.helms"
      :key="station"
      :transform="`translate(${x} ${y}) rotate(-90)`"
      :data-station="station"
      :data-in-command="inCommand === station"
      :stroke-width="stations.helm.width"
      class="fill-brand stroke-brand data-[in-command=true]:fill-attention data-[in-command=true]:stroke-attention"
    >
      <path
        :d="stations.helm.rim"
        fill="none"
      />
      <path
        :d="stations.helm.hub"
        stroke="none"
      />
      <path
        :d="stations.helm.spoke"
        fill="none"
      />
    </g>
  </g>
</template>
