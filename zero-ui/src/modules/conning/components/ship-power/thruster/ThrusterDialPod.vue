<script setup lang="ts">
import { computed, useId } from "vue";
import { useCompassAngle } from "../../compass";
import { THRUSTER_DIAL as dial } from "./thruster.consts";
import {
  getPropellerHalfTurn,
  getThrusterLevel,
  injectThrusterDialContext,
} from "./thruster.utils";

/**
 * The needle and pod of a thruster's dial, turned to the azimuth of the `SensorValue` around it:
 * at 0° the pod points aft, positive turns it clockwise and ±180° points it forward; from 180° to
 * -179° it turns the one degree, not round. Coloured by the dial's thruster mode. Nothing shows
 * while the azimuth is unknown.
 *
 * The pod is the propeller seen from above. While it runs its blades sweep round the pod's axis,
 * so from above they shorten and lengthen again, over a faint copy that keeps the pod in sight;
 * the more `power`, the faster.
 */
const props = defineProps<{ power?: unknown }>();

const { tone, maxPower } = injectThrusterDialContext();
/** No angle of its own: it takes the azimuth from the `SensorValue`. */
const angle = useCompassAngle(() => undefined);
const needleId = useId();

/**
 * The propeller turns while the thruster runs (it propels, manoeuvres or regenerates) with power,
 * the faster the more power.
 */
const halfTurn = computed(() =>
  tone.value.flow === "idle"
    ? undefined
    : getPropellerHalfTurn(getThrusterLevel(props.power, maxPower.value)),
);
const spinning = computed(() => halfTurn.value !== undefined);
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
      <path
        :d="dial.needle.path"
        :fill="`url(#${needleId})`"
      />
      <g :transform="dial.pod.transform">
        <path
          v-if="spinning"
          :d="dial.pod.path"
          class="thruster-dial-pod-ghost opacity-30"
        />
        <path
          :d="dial.pod.path"
          :class="{ 'thruster-dial-pod--spinning': spinning }"
          :style="spinning ? { animationDuration: `${halfTurn}s` } : undefined"
        />
      </g>
    </g>
  </svg>
</template>

<style scoped>
/* Seen from above, a blade turning round the pod's axis is as long as the cosine of its angle. */
.thruster-dial-pod--spinning {
  transform-box: fill-box;
  transform-origin: center;
  animation: thruster-dial-pod-spin 0.4s ease-in-out infinite alternate;
}

@keyframes thruster-dial-pod-spin {
  from {
    transform: scaleX(1);
  }
  to {
    transform: scaleX(-1);
  }
}

/* A still propeller needs no faint copy to stay in sight. */
@media (prefers-reduced-motion: reduce) {
  .thruster-dial-pod--spinning {
    animation: none;
  }

  .thruster-dial-pod-ghost {
    display: none;
  }
}
</style>
