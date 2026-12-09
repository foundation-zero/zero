<script setup lang="ts">
import { ValidationStatus } from "@/modules/domestic/types";
import { RiAlertLine } from "@remixicon/vue";
import { inject, Ref } from "vue";

defineProps<{ state?: ValidationStatus; title: string; selectable?: boolean }>();

const disabled = inject<Ref<boolean>>("disabled");
</script>

<template>
  <li
    class="relative flex aspect-5/3 flex-col justify-between rounded border border-border/50 bg-background px-[0.625em] py-[0.3em] transition-all sm:aspect-4/3 2xl:aspect-16/10"
    :class="{
      'cursor-pointer hover:bg-primary/15 hover:text-primary': selectable && !disabled,
      'cursor-wait': disabled,
      [state ?? ValidationStatus.UNKNOWN]: true,
    }"
  >
    <div class="absolute top-8 right-0 bottom-0 left-0">
      <slot name="background" />
    </div>
    <span class="flex w-full items-center">
      <slot name="top-left">
        <span class="overflow-hidden pr-1 text-sm text-ellipsis whitespace-nowrap">{{
          title
        }}</span>
      </slot>
      <span class="grow" />
      <slot name="top-right">
        <RiAlertLine class="h-[1.25em] w-[1.25em] text-primary" />
      </slot>
    </span>

    <span class="relative flex place-items-baseline justify-center text-4xl font-bold text-primary">
      <slot name="center" />
    </span>

    <span class="flex min-h-3 w-full items-center">
      <slot name="bottom-left" />
      <span class="grow" />
      <slot name="bottom-right" />
    </span>
  </li>
</template>

<style lang="scss" scoped>
li {
  &.ok {
    --primary: var(--color-constructive);

    svg {
      display: none;
    }
  }

  &.unknown {
    --primary: var(--color-primary);
  }

  &.warn {
    --primary: var(--color-warning);
  }
  &.fail {
    --primary: var(--color-destructive);
  }
}
</style>
