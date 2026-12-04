<script setup lang="ts">
import { cn, tScoped } from "@/modules/common/lib/utils";
import { ThrsModules } from "@/modules/thrapp/lib/consts";
import {
  ModeBadges,
  ModeBadgeSize,
  ModeTarget,
} from "@/modules/thrapp/mimics/components/mode-badge";
import { HTMLAttributes } from "vue";

const props = defineProps<{
  module?: keyof ThrsModules;
  targets?: ModeTarget[];
  class?: HTMLAttributes["class"];
}>();

const t = tScoped("thrapp.components.subNavigation");
</script>

<template>
  <div :class="cn('flex items-center gap-3', props.class)">
    <div class="hidden h-5 w-px shrink-0 bg-border-subtle lg:block" />
    <span class="shrink-0 text-xs leading-5 text-muted-foreground">{{ t("mode") }}</span>
    <div class="flex min-w-0 flex-wrap items-center gap-2">
      <ModeBadges
        :module="module"
        :targets="targets"
        :size="ModeBadgeSize.Navigation"
      />
    </div>
  </div>
</template>
