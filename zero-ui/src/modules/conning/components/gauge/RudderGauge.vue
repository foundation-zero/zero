<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { computed, type HTMLAttributes } from "vue";
import { getCompassPoint, useCompassAngle } from "../compass";
import { GAUGE_BOTTOM, RUDDER } from "./gauge.consts";
import { clampToScale, useGaugeValue } from "./gauge.utils";
import GaugeBand from "./GaugeBand.vue";
import GaugeLabel from "./GaugeLabel.vue";

/**
 * The rudder angle on a dial: port to the left in orange, starboard to the right in green, and the
 * angle as "10° P". Reads the value of the `SensorValue` around it, or its `angle` prop; without a
 * value it shows the dial and a placeholder.
 */
const props = withDefaults(
  defineProps<{ angle?: number | null; class?: HTMLAttributes["class"] }>(),
  { angle: undefined, class: undefined },
);

const reading = useGaugeValue(() => props.angle);
const turned = useCompassAngle(() => reading.value ?? null);

/** A rudder angle on the dial: port (negative) turns clockwise from the bottom, to the left. */
const toDial = (rudder: number) => GAUGE_BOTTOM - rudder * RUDDER.scale;
const END = RUDDER.max * RUDDER.scale;

/** The needle points down, so it turns by the dial angle's distance from the bottom. */
const needle = computed(() =>
  turned.value === undefined
    ? undefined
    : toDial(clampToScale(turned.value, RUDDER.max)) - GAUGE_BOTTOM,
);

const ticks = Array.from({ length: (RUDDER.max / RUDDER.ticks.step) * 2 + 1 }, (_, i) => {
  const rudder = -RUDDER.max + i * RUDDER.ticks.step;
  const major = rudder % RUDDER.ticks.majorStep === 0;
  const dial = toDial(rudder);
  const outer = getCompassPoint(dial, RUDDER.ticks.outer);
  const inner = getCompassPoint(dial, major ? RUDDER.ticks.inner : RUDDER.ticks.minorInner);
  return { rudder, x1: outer.x, y1: outer.y, x2: inner.x, y2: inner.y };
});

const labels = RUDDER.labels.values.flatMap((value) =>
  [-value, value].map((rudder) => ({ rudder, value })),
);
</script>

<template>
  <div :class="cn('relative size-[143px]', props.class)">
    <svg
      :viewBox="`${-RUDDER.radius} ${-RUDDER.radius} ${RUDDER.radius * 2} ${RUDDER.radius * 2}`"
      class="size-full overflow-visible"
      aria-hidden="true"
    >
      <circle
        :r="RUDDER.radius"
        class="fill-background"
      />
      <g class="[fill-opacity:0.8]">
        <GaugeBand
          :from="GAUGE_BOTTOM"
          :to="GAUGE_BOTTOM + END"
          v-bind="RUDDER.band"
          :fade="RUDDER.fades.port"
          class="text-accent-a-500"
        />
        <GaugeBand
          :from="GAUGE_BOTTOM - END"
          :to="GAUGE_BOTTOM"
          v-bind="RUDDER.band"
          :fade="RUDDER.fades.starboard"
          class="text-constructive"
        />
      </g>
      <line
        v-for="{ rudder, ...ends } in ticks"
        :key="rudder"
        v-bind="ends"
        :stroke-width="RUDDER.ticks.width + RUDDER.ticks.edge * 2"
        class="stroke-background"
      />
      <line
        v-for="{ rudder, ...ends } in ticks"
        :key="rudder"
        v-bind="ends"
        :stroke-width="RUDDER.ticks.width"
        class="stroke-brand-muted"
      />
      <GaugeLabel
        v-for="{ rudder, value } in labels"
        :key="rudder"
        :angle="toDial(rudder)"
        :radius="RUDDER.labels.radius"
      >
        {{ value }}
      </GaugeLabel>
      <path
        v-if="needle !== undefined"
        :d="RUDDER.needle.path"
        :transform="`rotate(${needle}) translate(${-RUDDER.needle.width / 2} 0)`"
        class="fill-brand"
      />
      <circle
        r="3"
        class="fill-brand"
      />
    </svg>
    <span
      class="text-foreground absolute inset-x-0 top-[38px] text-center text-sm leading-3.5 font-semibold"
    >
      <!-- The readout shows the same value as the drawing, even when `angle` overrides the field. -->
      <DerivedValue :value="reading"><FieldRenderer.RelativeBearing /></DerivedValue>
    </span>
  </div>
</template>
