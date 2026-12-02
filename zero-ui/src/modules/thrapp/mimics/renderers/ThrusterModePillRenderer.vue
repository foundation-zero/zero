<script setup lang="ts">
import { StatusPill } from "@/modules/common/components/status-pill";
import { tScoped } from "@/modules/common/lib/utils";
import { ThrusterMode } from "@/modules/thrapp/types/thrs";
import { toRef } from "vue";
import { FieldRenderer, FieldRendererProps } from ".";
import { THRUSTER_MODE_TONES } from "../components/thrusters";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<ThrusterMode>>();

const value = getFieldValue(toRef(props, "value"));

const t = tScoped("thrapp.mimics.thrusters.assets.modes");
</script>

<template>
  <StatusPill
    :tone="value ? THRUSTER_MODE_TONES[value] : 'idle'"
    :class="props.class"
  >
    <template v-if="value">{{ t(value.toLowerCase()) }}</template>
    <FieldRenderer.Placeholder v-else />
  </StatusPill>
</template>
