<script setup lang="ts">
import { StatusPill } from "@/modules/common/components/status-pill";
import { tScoped } from "@/modules/common/lib/utils";
import { PvtMode } from "@/modules/thrapp/types/thrs";
import { toRef } from "vue";
import { FieldRenderer, FieldRendererProps } from ".";
import { PVT_MODE_TONES } from "../components/pvt";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<PvtMode>>();

const value = getFieldValue(toRef(props, "value"));

const t = tScoped("thrapp.mimics.pvt.assets.modes");
</script>

<template>
  <StatusPill
    :tone="value ? PVT_MODE_TONES[value] : 'idle'"
    :class="props.class"
  >
    <template v-if="value">{{ t(value) }}</template>
    <FieldRenderer.Placeholder v-else />
  </StatusPill>
</template>
