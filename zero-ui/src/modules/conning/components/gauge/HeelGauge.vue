<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { DerivedValue } from "@/modules/thrapp/mimics/providers";
import { FieldRenderer } from "@/modules/thrapp/mimics/renderers";
import { computed, type HTMLAttributes } from "vue";
import { useCompassAngle } from "../compass";
import { GAUGE_BOTTOM, HEEL, HEEL_BOAT } from "./gauge.consts";
import { clampToScale, useGaugeValue } from "./gauge.utils";
import GaugeBand from "./GaugeBand.vue";
import GaugeLabel from "./GaugeLabel.vue";
import HeelBoat from "./HeelBoat.vue";

/**
 * The heel: the boat seen from behind, leaning over, with its keel on a scale below, from -45°
 * (orange) to 45° (green). Reads the value of the `SensorValue` around it, or its `angle` prop;
 * without a value the boat sits upright and the keel is left out.
 */
const props = withDefaults(
  defineProps<{ angle?: number | null; class?: HTMLAttributes["class"] }>(),
  { angle: undefined, class: undefined },
);

const reading = useGaugeValue(() => props.angle);
const turned = useCompassAngle(() => reading.value ?? null);
const heel = computed(() =>
  turned.value === undefined ? undefined : clampToScale(turned.value, HEEL.max),
);
</script>

<template>
  <div :class="cn('relative h-[142px] w-[157px]', props.class)">
    <svg
      :viewBox="`${-HEEL.width / 2} ${-HEEL.centre} ${HEEL.width} ${HEEL.height}`"
      class="size-full"
      aria-hidden="true"
    >
      <GaugeBand
        :from="GAUGE_BOTTOM"
        :to="GAUGE_BOTTOM + HEEL.max"
        v-bind="HEEL.band"
        :fade="HEEL.fades.port"
        class="text-accent-a-500"
      />
      <GaugeBand
        :from="GAUGE_BOTTOM - HEEL.max"
        :to="GAUGE_BOTTOM"
        v-bind="HEEL.band"
        :fade="HEEL.fades.starboard"
        class="text-constructive"
      />
      <GaugeLabel
        v-for="value in HEEL.labels.values"
        :key="value"
        :angle="GAUGE_BOTTOM - value"
        :radius="HEEL.labels.radius"
      >
        {{ value }}
      </GaugeLabel>
      <!-- A negative heel turns the boat clockwise, swinging its keel to the left. -->
      <g :transform="`rotate(${-(heel ?? 0)})`">
        <path
          v-if="heel !== undefined"
          :d="HEEL.needle.path"
          :transform="`translate(${-HEEL.needle.width / 2} ${HEEL.needle.offset})`"
          class="fill-brand"
        />
        <g :transform="`translate(0 ${HEEL_BOAT.offset})`">
          <HeelBoat />
        </g>
      </g>
    </svg>
    <span
      class="bg-dull text-foreground absolute top-[63.5px] left-1/2 -translate-x-1/2 px-1 py-0.5 text-sm leading-2.5 font-semibold"
    >
      <!-- The readout shows the same value as the drawing, even when `angle` overrides the field. -->
      <DerivedValue :value="reading"><FieldRenderer.Degree /></DerivedValue>
    </span>
  </div>
</template>
