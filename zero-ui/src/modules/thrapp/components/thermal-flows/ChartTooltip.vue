<script setup lang="ts">
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";
import { ChartTip } from "./thermal-flows.types";

/**
 * The design system tooltip for a chart mark. SVG marks can't be tooltip triggers themselves,
 * so the tooltip anchors to an invisible point where the pointer entered the mark.
 */
defineProps<{ tip?: ChartTip }>();
</script>

<template>
  <TooltipProvider>
    <!-- Remounted per mark, so the tooltip measures its anchor where the pointer entered. -->
    <Tooltip
      v-if="tip"
      :key="tip.key"
      :open="true"
    >
      <TooltipTrigger as-child>
        <span
          class="pointer-events-none fixed size-0"
          :style="{ left: `${tip.x}px`, top: `${tip.y}px` }"
          aria-hidden="true"
        />
      </TooltipTrigger>
      <TooltipContent
        side="top"
        :side-offset="10"
        class="pointer-events-none"
      >
        <div class="font-medium">{{ tip.title }}</div>
        <div
          v-if="tip.detail"
          class="opacity-80"
        >
          {{ tip.detail }}
        </div>
      </TooltipContent>
    </Tooltip>
  </TooltipProvider>
</template>
