<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { MAST_BASE_LOADS as loads } from "./mast-base-loads.consts";

/** A mast's name and load, centred under its arrow at `x`; the load shows above the name. */
const props = defineProps<{ x: number; class?: HTMLAttributes["class"] }>();
</script>

<template>
  <div
    :class="cn('absolute flex -translate-x-1/2 flex-col-reverse items-center gap-1', props.class)"
    :style="{ left: `${props.x}px`, top: `${loads.labels}px` }"
  >
    <slot />
  </div>
</template>
