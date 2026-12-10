<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { cn } from "@common/lib/utils";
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
      :stroke-width="stations.helm.width"
      :class="
        cn('fill-brand stroke-brand', {
          'fill-attention stroke-attention': inCommand === station,
        })
      "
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
