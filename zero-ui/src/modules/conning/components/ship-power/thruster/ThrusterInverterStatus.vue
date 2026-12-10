<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import type { ThrusterInverterPlace } from "./thruster.types";
import { useThrusterInverterState } from "./thruster.utils";

/**
 * Whether an inverter runs, in words, such as "=13.31-U101: running", for screen readers: the
 * drawing itself is hidden from them. Reads the value of the `SensorValue` around it.
 */
const props = defineProps<Pick<ThrusterInverterPlace, "inverter">>();

const t = tScoped("conning.shipPower");
const state = useThrusterInverterState();
</script>

<template>
  <li>{{ props.inverter }}: {{ t(`inverterStates.${state}`) }}</li>
</template>
