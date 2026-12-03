<script setup lang="ts">
import { useId } from "vue";
import HullDeckhouse from "./HullDeckhouse.vue";
import HullHatch from "./HullHatch.vue";
import { SHIP_HULL as hull } from "./ship-power.consts";
import { getStripeRows } from "./ship-power.utils";

/** The boat seen from above, without the parts that show data. Draw it in a `ShipPowerDrawing`. */
const stripesId = useId();

const { stripes } = hull.deck;
const stripeRows = getStripeRows(stripes.tile.height, stripes.tile.gap);
</script>

<template>
  <g>
    <pattern
      :id="stripesId"
      patternUnits="userSpaceOnUse"
      :patternTransform="stripes.transform"
      preserveAspectRatio="none"
      :viewBox="`0 0 ${stripes.tile.width} ${stripes.tile.height}`"
      width="1"
      height="1"
    >
      <path
        v-for="y in stripeRows"
        :key="y"
        :d="`M0 ${y}H${stripes.tile.width}`"
        stroke-width="0.5"
        class="stroke-border-subtle"
      />
    </pattern>

    <g :transform="`translate(${hull.body.x} ${hull.body.y})`">
      <path
        :d="hull.body.path"
        class="fill-background"
      />
      <path
        :d="hull.body.path"
        fill-opacity="0.1"
        stroke-width="0.972744"
        class="fill-brand stroke-brand"
      />
    </g>

    <HullDeckhouse
      v-for="(deckhouse, index) in hull.underDeck.deckhouses"
      :key="index"
      v-bind="deckhouse"
    />
    <HullHatch
      v-for="(hatch, index) in hull.underDeck.hatches"
      :key="index"
      v-bind="hatch"
    />

    <path
      :d="hull.deck.path"
      :transform="`translate(${hull.deck.x} ${hull.deck.y})`"
      :fill="`url(#${stripesId})`"
      fill-opacity="0.5"
      stroke-width="0.307252"
      class="stroke-brand-dull"
    />
    <path
      :d="hull.deckEdge.path"
      :transform="`translate(${hull.deckEdge.x} ${hull.deckEdge.y})`"
      stroke-width="0.530841"
      class="stroke-brand-dull fill-none"
    />
    <path
      :d="hull.stern.path"
      :transform="`translate(${hull.stern.x} ${hull.stern.y})`"
      stroke-width="0.530841"
      class="stroke-brand fill-none"
    />

    <HullDeckhouse
      v-for="(deckhouse, index) in hull.onDeck.deckhouses"
      :key="index"
      v-bind="deckhouse"
    />
    <HullHatch
      v-for="(hatch, index) in hull.onDeck.hatches"
      :key="index"
      v-bind="hatch"
    />

    <g
      :transform="`translate(${hull.helm.x} ${hull.helm.y})`"
      stroke-width="0.307252"
      class="stroke-brand-dull"
    >
      <path
        :d="hull.helm.seat"
        class="fill-dull stroke-none"
      />
      <path
        :d="hull.helm.seatLines"
        class="fill-none"
      />
      <path
        :d="hull.helm.console"
        class="fill-background"
      />
    </g>
  </g>
</template>
