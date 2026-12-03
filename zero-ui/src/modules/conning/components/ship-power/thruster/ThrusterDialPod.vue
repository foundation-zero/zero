<script setup lang="ts">
import { useId } from "vue";
import { useCompassAngle } from "../../compass";
import { THRUSTER_DIAL as dial } from "./thruster.consts";
import { injectThrusterDialContext } from "./thruster.utils";

/**
 * The needle and pod of a thruster's dial, turned to the azimuth of the `SensorValue` around it:
 * at 0° the pod points aft, at 180° forward, coloured by the dial's thruster mode. Nothing shows
 * while the azimuth is unknown.
 */
const { tone } = injectThrusterDialContext();
/** No angle of its own: it takes the azimuth from the `SensorValue`. */
const angle = useCompassAngle(() => undefined);
const needleId = useId();
</script>

<template>
  <svg
    :viewBox="dial.viewBox"
    class="absolute inset-0 size-full overflow-visible"
    aria-hidden="true"
  >
    <g
      v-if="angle !== undefined"
      :transform="`rotate(${angle} ${dial.centre} ${dial.centre})`"
      :class="tone.pod"
    >
      <defs>
        <linearGradient
          :id="needleId"
          gradientUnits="userSpaceOnUse"
          :x1="dial.centre"
          :y1="dial.needle.from"
          :x2="dial.centre"
          :y2="dial.needle.to"
        >
          <stop
            offset="0.32"
            class="[stop-color:var(--foreground)] [stop-opacity:0.05]"
          />
          <stop
            offset="0.77"
            class="[stop-color:var(--muted-foreground)]"
          />
        </linearGradient>
      </defs>
      <line
        :x1="dial.centre"
        :y1="dial.needle.from"
        :x2="dial.centre"
        :y2="dial.needle.to"
        :stroke="`url(#${needleId})`"
        :stroke-width="dial.needle.width"
        stroke-linecap="square"
      />
      <path
        :d="dial.pod.path"
        :transform="dial.pod.transform"
      />
    </g>
  </svg>
</template>
