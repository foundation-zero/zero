<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { provideRegion } from "../../../lib/conning.utils";
import BatteryFullIcon from "./BatteryFullIcon.vue";
import type { BatteryBankPlace } from "./battery-bank.types";

/**
 * A battery bank's card on the widget, its top left corner at `x`, `y`, named by its
 * `BatteryBankName`; put its parts inside.
 */
const props = defineProps<
  Pick<BatteryBankPlace, "x" | "y"> & { class?: HTMLAttributes["class"] }
>();

const titleId = provideRegion();
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="
      cn(
        'bg-background absolute flex w-13 flex-col items-center gap-2 rounded-2xl px-2 py-4 backdrop-blur-[24px]',
        props.class,
      )
    "
    :style="{ left: `${props.x}px`, top: `${props.y}px` }"
  >
    <BatteryFullIcon class="text-brand size-5" />
    <slot />
  </section>
</template>
