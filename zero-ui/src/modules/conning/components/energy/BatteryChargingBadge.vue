<script setup lang="ts">
import { Badge } from "@/components/ui/badge";
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { tScoped } from "@common/lib/utils";
import { BATTERY_CHARGING_BADGES } from "./energy.consts";
import type { BatteryChargingState } from "./energy.types";

/** Whether the batteries charge, from the `SensorValue` around it; unknown shows a placeholder. */
const state = getFieldValue<BatteryChargingState>();

const t = tScoped("conning.energy.chargingStates");
</script>

<template>
  <Badge
    :variant="state ? BATTERY_CHARGING_BADGES[state].variant : 'secondary'"
    class="h-5 rounded-md py-0 text-sm leading-3.5 [&>svg]:size-4"
  >
    <template v-if="state">
      <component :is="BATTERY_CHARGING_BADGES[state].icon" />
      {{ t(state) }}
    </template>
    <FieldRenderer.Placeholder v-else />
  </Badge>
</template>
