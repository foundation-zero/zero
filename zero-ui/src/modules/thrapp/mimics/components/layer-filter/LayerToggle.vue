<script setup lang="ts">
import { Switch } from "@/components/ui/switch";

/** One show/hide row of a view card: a switch and its label. */
const visible = defineModel<boolean>({ required: true });
</script>

<template>
  <label
    class="flex cursor-pointer items-center gap-4 text-sm leading-none font-medium whitespace-nowrap"
  >
    <Switch
      v-model="visible"
      class="h-6 w-12"
      thumb-class="size-4 data-[state=checked]:translate-x-6.75 data-[state=unchecked]:translate-x-0.75 data-[state=unchecked]:bg-border"
    />
    <slot />
  </label>
</template>
