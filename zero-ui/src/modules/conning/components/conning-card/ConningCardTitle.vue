<script setup lang="ts">
import { cn } from "@common/lib/utils";
import type { HTMLAttributes } from "vue";
import { injectRegionTitleId } from "../../lib/conning.utils";
import { CONNING_CARD_TITLE_SIZES } from "./conning-card.consts";
import { injectConningCardContext } from "./conning-card.utils";

/** The title of a card, styled for the card's size; an icon in a large card's title is sized. */
const props = defineProps<{ class?: HTMLAttributes["class"] }>();

const id = injectRegionTitleId();
const { size } = injectConningCardContext();
</script>

<template>
  <h2
    :id="id"
    :class="cn(CONNING_CARD_TITLE_SIZES[size], props.class)"
  >
    <slot />
  </h2>
</template>
