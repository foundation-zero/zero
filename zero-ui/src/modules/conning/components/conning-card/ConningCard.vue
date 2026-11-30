<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { type HTMLAttributes, toRef } from "vue";
import { provideRegion } from "../../lib/conning.utils";
import { CONNING_CARD_CLASS, CONNING_CARD_SIZES } from "./conning-card.consts";
import type { ConningCardSize } from "./conning-card.types";
import { provideConningCardContext } from "./conning-card.utils";

/**
 * A card of the Conning display, named by its title: large for the panels (Energy, Sailing),
 * default for the instruments and thrusters.
 */
const props = withDefaults(
  defineProps<{ size?: ConningCardSize; class?: HTMLAttributes["class"] }>(),
  { size: "default", class: undefined },
);

const titleId = provideRegion();
provideConningCardContext({ size: toRef(props, "size") });
</script>

<template>
  <section
    :aria-labelledby="titleId"
    :class="cn(CONNING_CARD_CLASS, CONNING_CARD_SIZES[props.size], props.class)"
  >
    <slot />
  </section>
</template>
