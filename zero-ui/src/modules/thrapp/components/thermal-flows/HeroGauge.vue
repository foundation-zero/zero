<script setup lang="ts">
import { computed } from "vue";
import { ROLE_COLOR } from "./thermal-flows.consts";
import { FlowRole } from "./thermal-flows.types";
import { arcPath } from "./thermal-flows.utils";

/** A half-circle gauge split into the given parts, with its value and label under it. */
const props = defineProps<{
  parts: { role: FlowRole; kW: number }[];
  value: string;
  label: string;
  note?: string;
}>();

const GAP = 0.015;

const arcs = computed(() => {
  const total = props.parts.reduce((sum, part) => sum + part.kW, 0) || 1;
  let angle = Math.PI;
  return props.parts
    .filter((part) => part.kW > 0)
    .map((part) => {
      const start = angle;
      angle += (Math.PI * part.kW) / total;
      return {
        role: part.role,
        path: arcPath(48, 62, start + GAP, Math.max(start + 2 * GAP, angle - GAP)),
      };
    });
});
</script>

<template>
  <figure class="flex flex-col items-center text-center">
    <svg
      viewBox="-64 -64 128 66"
      class="w-full max-w-32"
      aria-hidden="true"
    >
      <path
        :d="arcPath(48, 62, Math.PI, 2 * Math.PI)"
        class="fill-muted"
      />
      <path
        v-for="arc in arcs"
        :key="arc.role"
        :d="arc.path"
        :fill="ROLE_COLOR[arc.role]"
      />
    </svg>
    <figcaption class="-mt-1">
      <div class="font-headers text-xl font-bold tabular-nums">{{ value }}</div>
      <div class="text-sm">{{ label }}</div>
      <div
        v-if="note"
        class="text-[11px] text-muted-foreground"
      >
        {{ note }}
      </div>
    </figcaption>
  </figure>
</template>
