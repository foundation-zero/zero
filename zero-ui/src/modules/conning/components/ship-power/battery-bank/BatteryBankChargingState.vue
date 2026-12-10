<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { useBatteryChargingState } from "../../energy";

/**
 * Whether a bank charges, in words, for screen readers: the widget shows it only in the colour of
 * the bank's connection, which they don't see. Reads the value of the `SensorValue` around it.
 */
const t = tScoped("conning.energy.chargingStates");
const chargingState = useBatteryChargingState();
</script>

<template>
  <span class="sr-only">{{ t(chargingState ?? "unknown") }}</span>
</template>
