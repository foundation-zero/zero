<script setup lang="ts">
import { getFieldValue } from "@/modules/thrapp/mimics/providers";
import { computed } from "vue";
import { RING_COUPLING as shape } from "./ship-power.consts";
import type { RingCouplingPlace, RingCouplingState } from "./ship-power.types";

/**
 * A coupling in the ring, its top left corner at `x`, `y`: lit with its blade across its contacts
 * when closed, plain with its blade swung aside when open, and dimmed without its blade when its
 * state isn't known. Reads the value of the `SensorValue` around it: true when closed.
 */
const props = defineProps<Pick<RingCouplingPlace, "x" | "y" | "orientation">>();

const closed = getFieldValue<boolean>();
const state = computed<RingCouplingState>(() => {
  if (closed.value === true) return "closed";
  if (closed.value === false) return "open";
  return "unknown";
});
const bladeX = computed(() => (state.value === "closed" ? shape.centre : shape.openBlade));

/** Couplings across the bow and the stern are the upright drawing turned on its side. */
const transform = computed(() =>
  props.orientation === "vertical"
    ? `translate(${props.x} ${props.y})`
    : `translate(${props.x + shape.height / 2} ${props.y + shape.width / 2}) rotate(90) translate(${-shape.width / 2} ${-shape.height / 2})`,
);
</script>

<template>
  <g
    :transform="transform"
    :data-state="state"
    class="group"
  >
    <!-- Inset by half its stroke, so the outline stays within the coupling's width. -->
    <rect
      x="0.5"
      :y="shape.box.y"
      :width="shape.width - 1"
      :height="shape.box.height"
      class="fill-background stroke-muted-foreground group-data-[state=closed]:stroke-attention-dull group-data-[state=unknown]:stroke-border-subtle"
    />
    <g
      class="fill-foreground stroke-foreground group-data-[state=closed]:fill-attention group-data-[state=closed]:stroke-attention group-data-[state=unknown]:fill-disabled-foreground group-data-[state=unknown]:stroke-disabled-foreground"
    >
      <line
        :x1="shape.centre"
        :x2="shape.centre"
        :y2="shape.contacts.top"
      />
      <line
        :x1="shape.centre"
        :x2="shape.centre"
        :y1="shape.contacts.bottom"
        :y2="shape.height"
      />
      <line
        v-if="state !== 'unknown'"
        :x1="bladeX"
        :x2="bladeX"
        :y1="shape.contacts.top"
        :y2="shape.contacts.bottom"
      />
      <circle
        v-for="y in [shape.contacts.top, shape.contacts.bottom]"
        :key="y"
        :cx="shape.centre"
        :cy="y"
        :r="shape.contacts.radius"
        class="stroke-none"
      />
    </g>
  </g>
</template>
