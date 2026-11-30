<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { STATUS_PILL_TONES } from "./status-pill.consts";
import type { StatusPillTone } from "./status-pill.types";

/** The state of a system, such as a thruster's mode or a PVT circuit's. */
const props = defineProps<{ tone: StatusPillTone; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <span
    :class="
      cn(
        'rounded-lg py-0.5 pr-0.5 pl-2 text-xs leading-3 whitespace-nowrap',
        STATUS_PILL_TONES[props.tone],
        props.class,
      )
    "
  >
    <slot />
  </span>
</template>
