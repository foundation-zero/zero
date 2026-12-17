<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { PcsMode, SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { getMimicDataProvider, ModuleField } from "../../providers";
import { ModeBadge, ModeBadgeMode, ModeBadgeSize } from "../mode-badge";

const props = defineProps<{ source: ModuleField<SensorComponentType.Pcs> }>();

const t = tScoped("thrapp.mimics.pcs.modes");
const { getSensorValue } = getMimicDataProvider();

const pcs = getSensorValue(props.source);

const PCS_MODE_KEYS: Record<PcsMode, string> = {
  [PcsMode.Off]: "off",
  [PcsMode.Sailing]: "sailing",
  [PcsMode.Propulsion]: "propulsion",
  [PcsMode.Maneuvering]: "maneuvering",
  [PcsMode.Regeneration]: "regeneration",
};

const badge = computed(() => {
  const mode = pcs?.value?.mode?.value;
  const key = mode === undefined ? undefined : PCS_MODE_KEYS[mode];
  return { mode: ModeBadgeMode.Active, label: key ? t(key) : undefined };
});
</script>

<template>
  <ModeBadge
    v-bind="badge"
    :size="ModeBadgeSize.Asset"
  />
</template>
