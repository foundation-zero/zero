<script setup lang="ts">
import { ThrsControlPcmChargeStatus } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { computed, toRef } from "vue";
import { FieldRendererProps } from ".";
import { ChargeState, PcmChargeState } from "../components/pcm";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<ThrsControlPcmChargeStatus>>();

const value = getFieldValue(toRef(props, "value"));

const chargeStateByStatus: Record<ThrsControlPcmChargeStatus, ChargeState> = {
  [ThrsControlPcmChargeStatus.Full]: ChargeState.Full,
  [ThrsControlPcmChargeStatus.Empty]: ChargeState.Empty,
  [ThrsControlPcmChargeStatus.Intermediate]: ChargeState.HalfFull,
  [ThrsControlPcmChargeStatus.Unknown]: ChargeState.Unknown,
};

const state = computed<ChargeState | undefined>(() => {
  if (value.value === undefined) return undefined;
  return chargeStateByStatus[value.value];
});
</script>

<template>
  <PcmChargeState :state="state">
    <slot />
  </PcmChargeState>
</template>
