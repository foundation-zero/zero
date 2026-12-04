<script setup lang="ts">
import { computed } from "vue";
import { useBatteryChargingState } from "../../energy";
import { BATTERY_CONNECTION as connection } from "./battery-bank.consts";
import type { BatteryBankPlace } from "./battery-bank.types";

/**
 * A bank's connection to the ring, its top left corner at `x`, `y`: purple with the arrow towards
 * the ring while the bank supplies, green with the arrow towards the bank while it charges, grey
 * otherwise. Reads whether the bank charges from the `SensorValue` around it.
 */
const props = defineProps<BatteryBankPlace["connection"] & Pick<BatteryBankPlace, "side">>();

const chargingState = useBatteryChargingState();

/** A bank to starboard has its connection turned round, so its arrows still point the right way. */
const transform = computed(() =>
  props.side === "port"
    ? `translate(${props.x} ${props.y})`
    : `translate(${props.x + connection.width} ${props.y + connection.height}) rotate(180)`,
);
</script>

<template>
  <g
    :transform="transform"
    :data-charging-state="chargingState"
    class="group fill-disabled-foreground stroke-disabled-foreground"
  >
    <path
      :d="connection.line"
      stroke-width="2"
      stroke-linecap="square"
      class="fill-none group-data-[charging-state=charging]:stroke-energy-generation-medium group-data-[charging-state=discharging]:stroke-energy-consumption-medium"
    />
    <path
      :d="connection.supplying"
      class="stroke-none group-data-[charging-state=discharging]:fill-energy-consumption-medium"
    />
    <path
      :d="connection.charging"
      class="stroke-none group-data-[charging-state=charging]:fill-energy-generation-medium"
    />
  </g>
</template>
