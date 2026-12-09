<script setup lang="ts">
import { cn } from "@/modules/common/lib/utils";
import { computed, type HTMLAttributes } from "vue";
import { STRING_COLOUR_CLASSES, type StringColour } from "../bimini-view";
import { StringLabelSize } from "./string-label.consts";

/**
 * Label of a PV string: a dot in the string's colour and its name, from the default slot. The
 * `value` slot holds the primary value; a default-size label shows the `secondary` slot below it.
 */
const props = withDefaults(
  defineProps<{
    /** Colour of the dot; undefined leaves the dot out. */
    colour?: StringColour;
    size?: StringLabelSize;
    class?: HTMLAttributes["class"];
  }>(),
  { colour: undefined, size: StringLabelSize.Compact, class: undefined },
);

const slots = defineSlots<{ default?(): unknown; value?(): unknown; secondary?(): unknown }>();

const stacked = computed(() => props.size === StringLabelSize.Default && !!slots.value);
</script>

<template>
  <div
    :class="
      cn(
        'flex w-fit items-center rounded-sm bg-background font-ui text-[0.625rem] leading-2.5 font-normal whitespace-nowrap text-foreground',
        stacked ? 'flex-col gap-0.5 px-2 py-1' : 'gap-1 px-1.5 py-0.5',
        props.class,
      )
    "
    data-slot="string-label"
  >
    <div class="flex items-center gap-1">
      <span
        v-if="colour"
        :class="STRING_COLOUR_CLASSES[colour].dot"
        class="size-1.5 shrink-0 rounded-full"
        data-slot="string-label-dot"
      />
      <span
        v-if="slots.default"
        :class="{ 'opacity-75': slots.value && !stacked }"
      >
        <slot />
      </span>
    </div>
    <template v-if="slots.value">
      <span
        v-if="stacked"
        class="text-sm leading-3.5 font-medium"
      >
        <slot name="value" />
      </span>
      <slot
        v-else
        name="value"
      />
    </template>
    <span
      v-if="stacked && slots.secondary"
      class="flex items-center gap-1"
    >
      <slot name="secondary" />
    </span>
  </div>
</template>
