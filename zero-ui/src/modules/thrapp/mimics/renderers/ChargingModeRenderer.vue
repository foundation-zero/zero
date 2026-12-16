<script setup lang="ts">
import { ThrsControlPcmChargingState } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { computed, toRef } from "vue";
import { FieldRendererProps } from ".";
import { ChargingMode, PcmChargingMode } from "../components/pcm";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<ThrsControlPcmChargingState>>();

const value = getFieldValue(toRef(props, "value"));

const chargingModeByState: Record<ThrsControlPcmChargingState, ChargingMode> = {
  [ThrsControlPcmChargingState.Charging]: ChargingMode.Charging,
  [ThrsControlPcmChargingState.Discharging]: ChargingMode.Discharging,
  [ThrsControlPcmChargingState.Idle]: ChargingMode.Idle,
};

const mode = computed<ChargingMode | undefined>(() => {
  if (value.value === undefined) return undefined;
  return chargingModeByState[value.value];
});
</script>

<template>
  <PcmChargingMode :mode="mode">
    <slot />
  </PcmChargingMode>
</template>
