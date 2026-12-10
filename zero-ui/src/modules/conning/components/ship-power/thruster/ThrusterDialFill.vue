<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { LEVEL_BAR_SCALES, LevelBarSheen } from "../../level-bar";
import { THRUSTER_DIAL as dial, SHEEN_HALF_TURNS } from "./thruster.consts";
import {
  getPropellerHalfTurn,
  getThrusterLevel,
  injectThrusterDialContext,
} from "./thruster.utils";

/**
 * The fill of a thruster's disc, rising from the bottom with the power of the `SensorValue` around
 * it, used or regenerated, as a share of the dial's `maxPower`, inside the disc's edges, with a sheen sliding
 * up while the thruster regenerates and down while it uses power, keeping pace with the propeller.
 * Put it in a `ThrusterDialDisc`.
 */
const { tone, maxPower } = injectThrusterDialContext();
const power = getFieldValue<number>();
const level = computed(() => getThrusterLevel(power.value, maxPower.value));
const sheenDuration = computed(() => {
  const halfTurn = getPropellerHalfTurn(level.value);
  return halfTurn === undefined ? undefined : halfTurn * SHEEN_HALF_TURNS;
});

/** How far the edges reach into the disc, as a share of it. */
const inset = `${((dial.disc.radius - dial.disc.inner) / (dial.disc.radius * 2)) * 100}%`;
</script>

<template>
  <div
    class="absolute overflow-hidden rounded-full"
    :style="{ inset }"
  >
    <div
      class="absolute inset-x-0 bottom-0 overflow-hidden bg-linear-to-t transition-[height] duration-1000 ease-out motion-reduce:transition-none"
      :class="LEVEL_BAR_SCALES[tone.scale].fill"
      :style="{ height: `${level * 100}%` }"
    >
      <LevelBarSheen
        orientation="vertical"
        :flow="tone.flow"
        subtle
        :duration="sheenDuration"
      />
    </div>
  </div>
</template>
