<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import type { RingCouplingPlace } from "./ship-power.types";
import { useRingCouplingState } from "./ship-power.utils";

/**
 * A coupling's state in words, such as "Bow: closed", for screen readers: the drawing itself is
 * hidden from them. Reads the value of the `SensorValue` around it.
 */
const props = defineProps<Pick<RingCouplingPlace, "coupling">>();

const t = tScoped("conning.shipPower");
const state = useRingCouplingState();
</script>

<template>
  <li>{{ t(`couplings.${props.coupling}`) }}: {{ t(`couplingStates.${state}`) }}</li>
</template>
