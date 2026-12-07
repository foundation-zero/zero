<script setup lang="ts">
import { tScoped } from "@/modules/common/lib/utils";
import { computed } from "vue";
import { ModeBadge, ModeBadgeMode, ModeBadgeSize } from "../mode-badge";

// The callers pass the values they show per converter too, so the count always agrees with them.
const props = defineProps<{ active: (boolean | undefined)[] }>();

const items = tScoped("thrapp.tooltips.items");

const activeCount = computed(() => props.active.filter(Boolean).length);
</script>

<template>
  <ModeBadge
    :mode="activeCount ? ModeBadgeMode.Active : ModeBadgeMode.Idle"
    :label="items('activeCount', { active: activeCount, total: active.length })"
    :size="ModeBadgeSize.Asset"
  />
</template>
