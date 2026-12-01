<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { LEVEL_BAR_SCALES } from "./level-bar.consts";
import type { LevelBarScale } from "./level-bar.types";

/** A scale's colour and what its bar shows. */
const props = defineProps<{ scale: LevelBarScale; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <li
    :class="
      cn('text-foreground flex items-center gap-2 text-sm leading-3.5 font-medium', props.class)
    "
  >
    <span
      class="size-1 shrink-0 rounded-[1px]"
      :class="LEVEL_BAR_SCALES[props.scale].swatch"
    />
    <slot />
  </li>
</template>
