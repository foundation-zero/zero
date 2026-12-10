<script setup lang="ts">
import { cn } from "@common/lib/utils";
import { RiArrowDownSLine } from "@remixicon/vue";
import { reactiveOmit } from "@vueuse/core";
import type { SelectTriggerProps } from "reka-ui";
import { SelectIcon, SelectTrigger, useForwardProps } from "reka-ui";
import type { HTMLAttributes } from "vue";

const props = withDefaults(
  defineProps<SelectTriggerProps & { class?: HTMLAttributes["class"]; size?: "sm" | "default" }>(),
  { size: "default" },
);

const delegatedProps = reactiveOmit(props, "class", "size");
const forwardedProps = useForwardProps(delegatedProps);
</script>

<template>
  <SelectTrigger
    data-slot="select-trigger"
    :data-size="size"
    v-bind="forwardedProps"
    :class="
      cn(
        `h-9 px-4 py-2 has-[>svg]:px-3`,
        `inline-flex shrink-0 cursor-pointer items-center justify-between gap-2 rounded-md text-sm font-medium whitespace-nowrap transition-all outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50 disabled:pointer-events-none aria-invalid:border-destructive aria-invalid:ring-destructive/20 dark:aria-invalid:ring-destructive/40 [&_svg]:pointer-events-none [&_svg]:shrink-0 [&_svg:not([class*='size-'])]:size-4`,
        'data-[state=open]:text-brand-foreground bg-inverse text-inverse-foreground shadow-xs hover:bg-inverse-muted active:bg-brand disabled:bg-disabled disabled:text-disabled-foreground data-[state=open]:bg-brand',
        props.class,
      )
    "
  >
    <slot />
    <SelectIcon as-child>
      <RiArrowDownSLine class="size-4 opacity-50" />
    </SelectIcon>
  </SelectTrigger>
</template>
