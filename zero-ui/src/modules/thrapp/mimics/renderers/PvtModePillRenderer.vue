<script setup lang="ts">
import { StatusPill } from "@/modules/common/components/status-pill";
import { tScoped } from "@/modules/common/lib/utils";
import { ThrsControlPvtGroupControlModeName } from "@/modules/thrapp/lib/mqtt-graphql-enums.generated";
import { computed, toRef } from "vue";
import { FieldRenderer, FieldRendererProps } from ".";
import { PVT_MODE_TONES } from "../components/pvt";
import { getFieldValue } from "../providers";

const props = defineProps<FieldRendererProps<ThrsControlPvtGroupControlModeName>>();

const value = getFieldValue(toRef(props, "value"));
// A mode without a tone, such as one THRS adds later, is unknown here too.
const tone = computed(() => (value.value ? PVT_MODE_TONES[value.value] : undefined));

const t = tScoped("thrapp.mimics.pvt.assets.modes");
</script>

<template>
  <StatusPill
    :tone="tone ?? 'idle'"
    :class="props.class"
  >
    <template v-if="value && tone">{{ t(value) }}</template>
    <FieldRenderer.Placeholder v-else />
  </StatusPill>
</template>
