<script setup lang="ts">
import { tScoped } from "@common/lib/utils";
import { SensorValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { getChargingFlow, useBatteryChargingState } from "../../energy";
import { LevelBar } from "../../level-bar";
import { BATTERY_BANK_SCALES } from "./battery-bank.consts";
import type { BatteryBankPlace } from "./battery-bank.types";

/**
 * A bank's state of charge (a ratio, from `stateOfCharge`) on an upright 0–100 bar, coloured by
 * what the bank does (see `BATTERY_BANK_SCALES`), with a sheen moving up while it charges and
 * down while it supplies. Reads whether it charges from the `SensorValue` around it.
 */
const props = defineProps<Pick<BatteryBankPlace, "stateOfCharge">>();

const t = tScoped("conning.shipPower");
const chargingState = useBatteryChargingState();
const scale = computed(() => BATTERY_BANK_SCALES[chargingState.value ?? "idle"]);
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
        :flow="getChargingFlow(chargingState)"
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
