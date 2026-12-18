<script setup lang="ts">
import { ZERO_WORDMARK } from "@common/components/zero-logo";
import { useId } from "vue";
import { HEEL_BOAT as boat } from "./gauge.consts";

/** The boat seen from behind, centred on the origin; turn it to show the heel. */
const teakId = useId();
const wordmarkScale = boat.wordmark.width / ZERO_WORDMARK.width;
</script>

<template>
  <g :transform="`translate(${-boat.width / 2} ${-boat.height / 2})`">
    <linearGradient
      :id="teakId"
      gradientUnits="userSpaceOnUse"
      x1="53.2"
      y1="30.4"
      x2="53.2"
      y2="4.9"
    >
      <stop :stop-color="boat.teak[0]" />
      <stop
        offset="1"
        :stop-color="boat.teak[1]"
      />
    </linearGradient>
    <path
      :d="boat.hull"
      class="fill-dull stroke-brand"
    />
    <path
      :d="boat.deck"
      class="fill-dull"
    />
    <path
      :d="boat.deck"
      :fill="`url(#${teakId})`"
      fill-opacity="0.5"
      stroke-width="0.343"
      class="stroke-brand-dull"
    />
    <path
      :d="ZERO_WORDMARK.path"
      :transform="`translate(${boat.wordmark.x} ${boat.wordmark.y}) scale(${wordmarkScale})`"
      class="fill-foreground dark:fill-muted"
    />
  </g>
</template>
