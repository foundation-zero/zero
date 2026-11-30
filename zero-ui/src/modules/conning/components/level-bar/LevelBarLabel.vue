<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { getLevelBarLabelPosition } from "./level-bar.utils";

/** A label under a level bar at a level from 0 to 1, such as the reserve at 0.15. */
const props = defineProps<{ at: number; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :class="cn('absolute top-0 whitespace-nowrap', props.class)"
    :style="getLevelBarLabelPosition(props.at)"
  >
    <slot />
  </span>
</template>
