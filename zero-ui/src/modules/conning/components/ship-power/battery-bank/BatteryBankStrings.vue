<script setup lang="ts">
import { tScoped } from "@common/lib/utils";

/** How many battery strings the bank holds, as "12x". */
const props = defineProps<{ strings: number }>();

const t = tScoped("conning.shipPower");
</script>

<template>
  <span class="text-foreground text-sm leading-2.5 font-medium">
    {{ t("strings", { count: props.strings }) }}
  </span>
</template>
