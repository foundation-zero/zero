<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { getMimicDataProvider, ModuleField } from "../../providers";
import { ModeBadge, ModeBadgeMode, ModeBadgeSize } from "../mode-badge";
import { PCS_MODE_KEYS } from "./pcs.consts";

const props = defineProps<{ source: ModuleField<SensorComponentType.Pcs> }>();

const t = tScoped("thrapp.mimics.pcs.modes");
const { getSensorValue } = getMimicDataProvider();

const pcs = getSensorValue(props.source);

const label = computed(() => {
  const mode = pcs?.value?.mode?.value;
  const key = mode === undefined ? undefined : PCS_MODE_KEYS[mode];
  return key ? t(key) : undefined;
});
</script>

<template>
  <ModeBadge
    v-if="label"
    :mode="ModeBadgeMode.Active"
    :label="label"
    :size="ModeBadgeSize.Asset"
  />
</template>
