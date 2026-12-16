<script setup lang="ts">
import { ThrsControlPcsMode } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { SensorComponentType } from "@/modules/thrapp/types/thrs";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { getMimicDataProvider, ModuleField } from "../../providers";
import { ModeBadge, ModeBadgeMode, ModeBadgeSize } from "../mode-badge";

const props = withDefaults(defineProps<{ source: ModuleField<SensorComponentType.Pcs> }>(), {});

const { t } = useI18n();
const { getSensorValue } = getMimicDataProvider();

const pcs = getSensorValue(props.source);

const modeLabelMap = {
  [ThrsControlPcsMode.Off]: {
    mode: ModeBadgeMode.Active,
    label: t("thrapp.mimics.thrusters.assets.modes.OFF"),
  },
  [ThrsControlPcsMode.Sailing]: {
    mode: ModeBadgeMode.Active,
    label: t("thrapp.mimics.thrusters.assets.modes.SAILING"),
  },
  [ThrsControlPcsMode.Propulsion]: {
    mode: ModeBadgeMode.Active,
    label: t("thrapp.mimics.thrusters.assets.modes.PROPULSION"),
  },
  [ThrsControlPcsMode.Maneuvering]: {
    mode: ModeBadgeMode.Active,
    label: t("thrapp.mimics.thrusters.assets.modes.MANEUVERING"),
  },
  [ThrsControlPcsMode.Regeneration]: {
    mode: ModeBadgeMode.Active,
    label: t("thrapp.mimics.thrusters.assets.modes.REGENERATION"),
  },
};

const mode = computed(() => {
  const modeKey = (pcs?.value?.mode?.value as ThrsControlPcsMode) ?? ThrsControlPcsMode.Off;
  return modeLabelMap[modeKey];
});
</script>

<template>
  <ModeBadge
    v-bind="mode"
    :size="ModeBadgeSize.Asset"
  />
</template>
