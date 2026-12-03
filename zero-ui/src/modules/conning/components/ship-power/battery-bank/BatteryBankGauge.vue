<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { useBatteryChargingState } from "../../energy";
import { LevelBar } from "../../level-bar";
import type { BatteryBankPlace } from "./battery-bank.types";

/**
 * A bank's state of charge (a ratio, from `stateOfCharge`) on an upright 0–100 bar: in the
 * consumption colours while the bank supplies, in the generation colours otherwise. Reads whether
 * it charges from the `SensorValue` around it.
 */
const props = defineProps<Pick<BatteryBankPlace, "stateOfCharge">>();

const t = tScoped("conning.shipPower");
const chargingState = useBatteryChargingState();
const scale = computed(() =>
  chargingState.value === "discharging" ? "consumption" : "generation",
);
</script>

<template>
  <div class="flex flex-col items-center gap-[7px]">
    <span
      class="text-border text-sm leading-2.5 font-medium"
      aria-hidden="true"
    >
      100
    </span>
    <SensorValue :source="props.stateOfCharge">
      <LevelBar
        :aria-label="t('stateOfCharge')"
        :scale="scale"
        orientation="vertical"
        size="sm"
        class="h-[62px] shadow-[inset_0_4px_4px_rgb(0_0_0/0.25)]"
      />
    </SensorValue>
    <span
      class="text-border text-sm leading-2.5 font-medium"
      aria-hidden="true"
    >
      0
    </span>
  </div>
</template>
